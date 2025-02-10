import json
import os
import sys
import time
from argparse import ArgumentParser
from google.cloud import storage
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pytz
import ray
import requests
from datasets import load_dataset
from dynaconf import Dynaconf
from ray.util.placement_group import placement_group
from ray.util.scheduling_strategies import PlacementGroupSchedulingStrategy
from tqdm import tqdm

# define arg parser
parser = ArgumentParser()
parser.add_argument(
    "--cfg", "-c", type=str, help="Path to the config file", required=True
)
parser.add_argument(
    "--max_restarts",
    "-ra",
    type=int,
    help="max restarts for a failed actor creation",
    default=1,
)
parser.add_argument(
    "--max_task_retries", "-rt", type=int, help="max retries for a failed task", default=1
)

parser.add_argument(
    "--min_wait_time","-mwt", type=int, help="min wait time for api rate limit in seconds", default=5
)

args = parser.parse_args() # load the script args

cfg = Dynaconf(settings_files=[args.cfg]) # load the script config
api_keys = cfg.llm_provider.api_keys

shard = cfg.hf_dataset.shard # shard to be processed
print(f"Processing {shard=}")
bucket_name = cfg.gcs.bucket_name 
folder_name = f"shard_{shard}"
print(f"Checkpoint {bucket_name=}")
gcs_credentials = cfg.gcs.credentials
storage_client = storage.Client.from_service_account_json(gcs_credentials)
bucket = storage_client.bucket(bucket_name)

checkpoint_foldername= cfg.checkpoints.folder 
checkpoint_folderpath = Path(checkpoint_foldername)
exclude_paths = [str(i.resolve()) for i in checkpoint_folderpath.iterdir()]

runtime_env = {
    "pip": ["datasets", "virtualenv"],
    "env_vars":{
        **{f'CEREBRAS_API_KEY_{i}' : j for i,j in enumerate(api_keys)}
    },
    'excludes': exclude_paths
}

indian_timezone = pytz.timezone('Asia/Kolkata')
indian_time = datetime.now(indian_timezone)
timestamp = indian_time.strftime('%Y%m%d%H%M%S')

dataset = load_dataset(cfg.hf_dataset.name, token = cfg.hf_dataset.token, split = f"shard_{shard}") # load the dataset

def list_and_read_json_files(bucket_name, storage_client, folder_name):
    all_ids = []
    blobs = storage_client.list_blobs(bucket_name, prefix = folder_name)
    for blob in blobs:
        if blob.name.endswith(".json"):  # Filter JSON files
            content = blob.download_as_text()
            try:
                data = json.loads(content)
                if isinstance(data, str):
                    data = json.loads(data)
                ids = list(data.keys())
                all_ids.extend(ids)
            except Exception as e:
                print(f"Error reading the json checkpoint {blob.name} on {bucket_name} hence exiting...\n{e}") 
                sys.exit(0)
    return all_ids

def test_gcs_upload(test_blob_name, storage_client, bucket):
    try:
        blob = bucket.blob(test_blob_name)
        test_content = "This is a test upload to validate GCS access."
        blob.upload_from_string(test_content, content_type="text/plain")
        blob.delete()
        return True
    except Exception as e:
        print(f"GCS not working, hence exiting...:\n{e}")
        sys.exit(0)
        return False

storage_working = test_gcs_upload("test.txt", storage_client=storage_client, bucket=bucket)

def upload_to_gcp(json_data, destination_blob_name, storage_client, bucket, folder_name):
    path = folder_name + "/" + destination_blob_name
    blob = bucket.blob(path)
    blob.upload_from_string(json.dumps(json_data), content_type="application/json")


checkpoint_foldername= cfg.checkpoints.folder 
checkpoint_folderpath = Path(checkpoint_foldername)
checkpoint_folderpath.mkdir(parents=True, exist_ok=True)

all_processed_ids = list_and_read_json_files(bucket_name=bucket_name, storage_client=storage_client, folder_name = folder_name)
        
checkpoint_filepath = checkpoint_folderpath / f"results_{timestamp}.jsonl"
failed_ids_filepath = checkpoint_folderpath / f"failed_{timestamp}.jsonl"

print(f"Length of dataset: {len(dataset)}")
dataset = dataset.filter(lambda x: x['id'] not in all_processed_ids) # filter already processed ids
print(f"Length of dataset after removing already processed entries: {len(dataset)}")

dataset = dataset.select(range(100)) # for testing

ray.init(runtime_env = runtime_env)

dataset_ray = ray.data.from_huggingface(dataset)

@ray.remote
class Generator:
    def __init__(self, limits, model, base_url, temperature, max_completion_tokens, seed, top_p, stream):
        self.limits = limits
        self.usage = defaultdict(lambda: defaultdict(int))  # usage["requests"]["minute"]
        self.last_reset_time = {"minute": time.time(), "hour": time.time(), "day": time.time()}
        self.api_key = self.get_api_key()
        self.ip = self.get_node_rank()[1]
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.max_completion_tokens = max_completion_tokens
        self.seed = seed
        self.top_p = top_p
        self.stream = stream

    def reset_counters(self):
        current_time = time.time()
        for period, interval in [("minute", 60), ("hour", 3600), ("day", 86400)]:
            if current_time - self.last_reset_time[period] >= interval:
                self.usage["requests"][period] = 0
                self.usage["tokens"][period] = 0
                self.last_reset_time[period] = current_time
        print("Counters reset for all periods.")
    
    def wait_for_reset(self, period, limit_type):
        current_time = time.time()
        interval = {"minute": 60, "hour": 3600, "day": 86400}[period]
        time_to_wait = interval - (current_time - self.last_reset_time[period])
        if time_to_wait > 0:
            print(f"{limit_type.capitalize()} limit exceeded for {period}. Waiting for {time_to_wait:.2f} seconds to reset...")
            while time_to_wait > 0:
                print(f"Time remaining for {period} reset: {time_to_wait:.2f} seconds")
                time.sleep(min(args.min_wait_time, time_to_wait))
                time_to_wait = interval - (time.time() - self.last_reset_time[period])
        print(f"{period.capitalize()} {limit_type} limit has been reset.")
        self.reset_counters()
    
    def check_and_update_usage(self, tokens_used):

        for period in ["minute", "hour", "day"]:
            period_usage_requests = self.usage["requests"][period]
            period_limit_requests = self.limits["requests"][period]
            period_usage_tokens = self.usage["tokens"][period]
            period_limit_tokens = self.limits["tokens"][period]

            if period_usage_requests >= period_limit_requests:
                self.wait_for_reset(period, "request")

            if (period_usage_tokens + tokens_used) > period_limit_tokens:
                self.wait_for_reset(period, "token")

            self.usage["requests"][period] += 1
            self.usage["tokens"][period] += tokens_used

        print(f"Usage so far for node with api key: {self.api_key} on ip: {self.ip}")
        for period in ["minute", "hour", "day"]:
            print(f"{period.capitalize()}:", end = " ")
            print(f"Tokens: {self.usage['tokens'][period]}", end = " ")
            print(f"Requests: {self.usage['requests'][period]}", end = "\n")

    def generate(self, messages:list | None = None, tokens:int | None = None, id:str | None = None):
        headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + self.api_key
            }

        json_data = {
            'model': self.model, 
            'stream': self.stream, 
            'messages': messages,
            'temperature': self.temperature, 
            'max_completion_tokens': self.max_completion_tokens, 
            'seed': self.seed,
            'top_p': self.top_p, 
            }

        # self.check_and_update_usage(tokens_used = tokens)
        response = requests.post(self.base_url, headers=headers, json=json_data)

        if response.status_code == 200:
            tokens_used = response.json()['usage']['total_tokens']
            res = response.json()['choices'][0]['message']['content']
            dic = dict(role = "assistant", content = res)
            messages.append(dic)
            indian_timezone = pytz.timezone('Asia/Kolkata')
            indian_time = datetime.now(indian_timezone)
            timestamp = indian_time.strftime('%Y%m%d%H%M%S')
            self.check_and_update_usage(tokens_used = tokens_used)
            return dict(id = id, messages = messages, status_code = response.status_code, ip = self.ip, timestamp = timestamp)
        else:
            indian_timezone = pytz.timezone('Asia/Kolkata')
            indian_time = datetime.now(indian_timezone)
            timestamp = indian_time.strftime('%Y%m%d%H%M%S')
            dic = dict(id = id, status_code = response.status_code, reason = response.reason, ip = self.ip, timestamp = timestamp)
            return dic
 
    def get_api_key(self):
        node_rank = self.get_node_rank()[0]
        api_key = os.getenv(f"CEREBRAS_API_KEY_{node_rank}")
        return api_key

    def get_node_rank(self):
        current_ip = ray.util.get_node_ip_address()
        nodes = ray.nodes()
        for ind, node in enumerate(nodes):
            if node["NodeManagerAddress"] == current_ip and node["Alive"]:
                return ind, current_ip
        return 0, current_ip

world_size = len([i for i in ray.nodes() if i["Alive"]]) # num of workers
names = [i['NodeManagerHostname'] for i in ray.nodes() if i['Alive']] # names of workers
ips = [i['NodeManagerAddress'] for i in ray.nodes() if i['Alive']] # ips of workers
names = ", ".join(names)
dataset_size = dataset_ray.count()
batch_size = dataset_ray.count() // world_size
num_ips = len(set(ips)) # num unique ips

print("=="*10, "Cluster Details", "=="*10, sep = "")
print(f"Nodes: {names}")
print(f"{num_ips=}")
print(f"{world_size=}")
print(f"{dataset_size=}")
print(f"{batch_size=}")
print("=="*25)

assert num_ips == world_size, "Number of ips should be equal to number of world_size"

# load the llm provider details from config
llm_config = cfg.llm_provider
model = llm_config.model
base_url = llm_config.base_url
temperature = llm_config.temperature
max_completion_tokens = llm_config.max_completion_tokens
seed = llm_config.seed
top_p = llm_config.top_p
stream = llm_config.stream
limits = {
    "requests": {
        "minute": llm_config.rate_limits.requests.minute,
        "hour": llm_config.rate_limits.requests.hour,
        "day": llm_config.rate_limits.requests.day,
        },
    "tokens": {
        "minute": llm_config.rate_limits.tokens.minute,
        "hour": llm_config.rate_limits.tokens.hour,
        "day": llm_config.rate_limits.tokens.day,
    }
}

print("Distributing tasks across the cluster...")
all_object_ids = [] # store the object references
for ind, batch in enumerate(dataset_ray.iter_batches(batch_size= batch_size, batch_format="numpy")):
    if ind == world_size:
        break
    object_ids = []
    pg = placement_group([{"CPU": 1}], strategy="SPREAD")
    ss = PlacementGroupSchedulingStrategy(placement_group=pg, placement_group_capture_child_tasks=True)
    gen = Generator.options(
        name = f"{ind}",
        num_cpus = 1,
        num_gpus = 0,
        scheduling_strategy = ss,
        max_restarts=0,
        max_task_retries=0).remote(
            limits = limits,
            model = model,
            base_url = llm_config.base_url,
            temperature = temperature,
            max_completion_tokens = max_completion_tokens,
            seed = seed,
            top_p = top_p,
            stream = stream
            ) 
    api_key = ray.get(gen.get_api_key.remote())
    ip = ray.get(gen.get_node_rank.remote())[1]
    print(f"api key: {api_key} on ip: {ip}")
    token_batch = [int(i) for i in batch['tokens']]
    message_batch = [list(i) for i in batch['messages']]
    ids_batch = [str(i) for i in batch['id']]
    for ind_batch in range(len(message_batch)):
        messages = message_batch[ind_batch]
        tokens = token_batch[ind_batch]
        id = ids_batch[ind_batch]
        object_ids.append(gen.generate.remote(messages = messages, tokens = tokens, id = id))
    all_object_ids.extend(object_ids)

# for ind, batch in enumerate(dataset_ray.iter_batches(batch_size= batch_size, batch_format="numpy")):
#     if ind == world_size:
#         break
#     gen = ray.get_actor(f"{ind}", namespace="hello")
#     # api_key = ray.get(gen.get_api_key.remote())
#     ip = ray.get(gen.get_node_rank.remote())[1]
#     # print(f"api key: {api_key} on ip: {ip}")
#     token_batch = [int(i) for i in batch['tokens']]
#     message_batch = [list(i) for i in batch['messages']]
#     ids_batch = [str(i) for i in batch['id']]
#     for ind_batch in range(len(message_batch)):
#         messages = message_batch[ind_batch]
#         tokens = token_batch[ind_batch]
#         id = ids_batch[ind_batch]
#         object_ids.append(gen.generate.remote(messages = messages, tokens = tokens, id = id))
#     all_object_ids.extend(object_ids)


print("Collecting results...")
results = {}
# results_lis = []
failed_requests = {}
# failed_requests_lis = []
gcs_checkpoint_name = checkpoint_filepath.stem + ".json"
gcs_failed_name = failed_ids_filepath.stem + ".json"

for i in tqdm(all_object_ids, total=len(all_object_ids)):
    try:
        res = ray.get(i)
        id = res['id']
        ip = res['ip']
        timestamp = res['timestamp']
        if res["status_code"] == 200:
            messages = res["messages"]
            results.setdefault(id, {})
            results[id] = dict(id = id, messages=messages, ip=ip, timestamp=timestamp)
            curr_datapoint = json.dumps(results[id]) 
            with open(str(checkpoint_filepath), "a") as f:
                f.write(curr_datapoint + "\n")
                f.flush()
            # results_lis.append(curr_datapoint)

            if len(results) % 10 == 0:
                upload_to_gcp(json.dumps(results), destination_blob_name=gcs_checkpoint_name, storage_client=storage_client, bucket=bucket, folder_name = folder_name)
            # checkpoint_filepath.write_text(json.dumps(results, indent = 1))
        else:
            reason = res["reason"]
            failed_requests.setdefault(id, {})
            failed_requests[id] = dict(id = id, ip=ip, reason=reason, timestamp=timestamp)
            curr_failed_datapoint = json.dumps(failed_requests[id]) 
            with open(str(failed_ids_filepath), "a") as f:
                f.write(curr_failed_datapoint + "\n")
                f.flush()
            # failed_requests_lis.append(curr_failed_datapoint)

            # if len(failed_requests) % 100 == 0:
            #     upload_to_gcp(json.dumps(failed_requests), destination_blob_name=gcs_failed_name, storage_client=storage_client, bucket=bucket)
            # failed_ids_filepath.write_text(json.dumps(failed_requests, indent = 1))


    except ray.exceptions.RayActorError:
        print("Actor Failure")  # if actor fails, skip the task

    except Exception as e:
        print(f"Exception: {e}")
        ray.cancel(i, force=True)  # skip the failed task

upload_to_gcp(json.dumps(results), destination_blob_name=gcs_checkpoint_name, storage_client=storage_client, bucket=bucket, folder_name=folder_name)
# upload_to_gcp(json.dumps(failed_requests), destination_blob_name=gcs_failed_name, storage_client=storage_client, bucket=bucket)