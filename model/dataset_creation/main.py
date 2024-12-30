import json
import os
import time
from argparse import ArgumentParser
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

runtime_env = {
    "pip": ["datasets", "virtualenv"],  # deps
    "env_vars": {
        **{f"API_KEY_{i}": j for i, j in enumerate(api_keys)}
    },  # env across nodes
}

dataset = load_dataset(
    cfg.hf_dataset.name, token=cfg.hf_dataset.token
)  # load the dataset

checkpoint_foldername = cfg.checkpoints.folder
checkpoint_folderpath = Path(checkpoint_foldername)
checkpoint_folderpath.mkdir(parents=True, exist_ok=True)

# load the dataset and filter out already processed examples
all_processed_ids = []
for i in checkpoint_folderpath.iterdir():
    if i.is_file() and i.name.startswith("results") and i.suffix == ".json":
        filecontent = i.read_text()
        fileobject = json.loads(filecontent)
        processed_ids = list(fileobject.keys())
        all_processed_ids.extend(processed_ids)

indian_timezone = pytz.timezone("Asia/Kolkata")
indian_time = datetime.now(indian_timezone)
timestamp = indian_time.strftime("%Y%m%d%H%M%S")
checkpoint_filepath = (
    checkpoint_folderpath / f"results_{timestamp}.json"
)  # path to store the succeeded results
failed_ids_filepath = (
    checkpoint_folderpath / f"failed_{timestamp}.json"
)  # path to store the failed ids

print(f"Length of dataset: {len(dataset['train'])}")
dataset = dataset.filter(
    lambda x: x["id"] not in all_processed_ids
)  # filter already processed ids
print(
    f"Length of dataset after removing already processed entries: {len(dataset['train'])}"
)

ray.init(runtime_env=runtime_env)  # initialize ray
dataset_ray = ray.data.from_huggingface(dataset['train'])  # create a ray dataset from hf_dataset


@ray.remote(
    num_cpus=1,
    num_gpus=0,
    max_restarts=args.max_restarts,
    max_task_retries=args.max_task_retries,
)
class Generator:
    def __init__(
        self,
        limits,
        model,
        base_url,
        temperature,
        max_completion_tokens,
        seed,
        top_p,
        stream,
    ):
        self.limits = limits
        self.usage = defaultdict(
            lambda: defaultdict(int)
        )  # usage["requests"]["minute"]
        self.last_reset_time = {
            "minute": time.time(),
            "hour": time.time(),
            "day": time.time(),
        }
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
            print(
                f"{limit_type.capitalize()} limit exceeded for {period}. Waiting for {time_to_wait:.2f} seconds to reset..."
            )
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
            print(f"{period.capitalize()}:", end=" ")
            print(f"Tokens: {self.usage['tokens'][period]}", end=" ")
            print(f"Requests: {self.usage['requests'][period]}", end="\n")

    def generate(
        self,
        messages: list | None = None,
        tokens: int | None = None,
        id: str | None = None,
    ):
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + self.api_key,
        }

        json_data = {
            "model": self.model,
            "stream": self.stream,
            "messages": messages,
            "temperature": self.temperature,
            "max_completion_tokens": self.max_completion_tokens,
            "seed": self.seed,
            "top_p": self.top_p,
        }

        self.check_and_update_usage(tokens_used=tokens)
        response = requests.post(self.base_url, headers=headers, json=json_data)

        if response.status_code == 200:
            res = response.json()["choices"][0]["message"]["content"]
            dic = dict(role="assistant", content=res)
            messages.append(dic)
            indian_timezone = pytz.timezone("Asia/Kolkata")
            indian_time = datetime.now(indian_timezone)
            timestamp = indian_time.strftime("%Y%m%d%H%M%S")
            return dict(
                id=id,
                messages=messages,
                status_code=response.status_code,
                ip=self.ip,
                timestamp=timestamp,
            )
        else:
            indian_timezone = pytz.timezone("Asia/Kolkata")
            indian_time = datetime.now(indian_timezone)
            timestamp = indian_time.strftime("%Y%m%d%H%M%S")
            dic = dict(
                id=id,
                status_code=response.status_code,
                reason=response.reason,
                ip=self.ip,
                timestamp=timestamp,
            )
            return dic

    def get_api_key(self):
        node_rank = self.get_node_rank()[0]
        api_key = os.getenv(f"API_KEY_{node_rank}")
        return api_key

    def get_node_rank(self):
        current_ip = ray.util.get_node_ip_address()
        nodes = ray.nodes()
        for ind, node in enumerate(nodes):
            if node["NodeManagerAddress"] == current_ip and node["Alive"]:
                return ind, current_ip
        return 0, current_ip


world_size = len([i for i in ray.nodes() if i["Alive"]])  # num of workers
names = [
    i["NodeManagerHostname"] for i in ray.nodes() if i["Alive"]
]  # names of workers
ips = [i["NodeManagerAddress"] for i in ray.nodes() if i["Alive"]]  # ips of workers
names = ", ".join(names)
num_api_keys = len(api_keys)
dataset_size = dataset_ray.count()
batch_size = dataset_ray.count() // world_size
num_ips = len(set(ips))  # num unique ips

print("==" * 10, "Cluster Details", "==" * 10, sep="")
print(f"Nodes: {names}")
print(f"{num_api_keys=}")
print(f"{num_ips=}")
print(f"{world_size=}")
print(f"{dataset_size=}")
print(f"{batch_size=}")
print("==" * 25)

assert num_ips == world_size, f"Number of ips ({num_ips}) should be equal to world_size ({world_size})"
assert num_ips <= num_api_keys, f"Number of ips({num_ips}) should be less than or equal to number of api keys ({num_api_keys})"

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
    },
}

all_object_ids = []  # store the object references / futures
for ind, batch in enumerate(
    dataset_ray.iter_batches(batch_size=batch_size, batch_format="numpy")
):
    object_ids = []
    pg = placement_group(
        [{"CPU": 1}], strategy="STRICT_SPREAD"
    )  # one cpu for each node
    ss = PlacementGroupSchedulingStrategy(
        placement_group=pg, placement_group_capture_child_tasks=True
    )
    gen = Generator.options(scheduling_strategy=ss).remote(
        limits=limits,
        model=model,
        base_url=llm_config.base_url,
        temperature=temperature,
        max_completion_tokens=max_completion_tokens,
        seed=seed,
        top_p=top_p,
        stream=stream,
    )
    api_key = ray.get(gen.get_api_key.remote())
    ip = ray.get(gen.get_node_rank.remote())[1]
    print(f"api key: {api_key} on ip: {ip}")
    token_batch = [int(i) for i in batch["tokens"]]
    message_batch = [list(i) for i in batch["messages"]]
    ids_batch = [str(i) for i in batch["id"]]
    for ind_batch in range(len(message_batch)):
        messages = message_batch[ind_batch]
        tokens = token_batch[ind_batch]
        id = ids_batch[ind_batch]
        object_ids.append(gen.generate.remote(messages=messages, tokens=tokens, id=id))
    all_object_ids.extend(object_ids)


results = {}
failed_requests = {}
for i in tqdm(all_object_ids, total=len(all_object_ids)):
    try:
        res = ray.get(i)
        id = res['id']
        ip = res['ip']
        timestamp = res['timestamp']
        if res["status_code"] == 200:
            messages = res["messages"]
            results.setdefault(id, {})
            results[id] = dict(messages=messages, ip=ip, timestamp=timestamp)
            with open(str(checkpoint_filepath), "w") as f:
                f.write(json.dumps(results, indent=1))
                f.flush()
            # checkpoint_filepath.write_text(json.dumps(results, indent = 1))
        else:
            reason = res["reason"]
            failed_requests.setdefault(id, {})
            failed_requests[id] = dict(ip=ip, reason=reason, timestamp=timestamp)
            with open(str(failed_ids_filepath), "w") as f:
                f.write(json.dumps(results, indent=1))
                f.flush()
            # failed_ids_filepath.write_text(json.dumps(failed_requests, indent = 1))

    except ray.exceptions.RayActorError:
        print("Actor Failure")  # if actor fails, skip the task

    except Exception as e:
        print(f"Exception: {e}")
        ray.cancel(i, force=True)  # skip the failed task
