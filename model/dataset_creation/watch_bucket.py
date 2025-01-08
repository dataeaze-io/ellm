import json
import time
from google.cloud import storage
import schedule
from dynaconf import Dynaconf
import sys
import json
from argparse import ArgumentParser
from functools import partial
# define arg parser


def list_and_read_json_files(bucket_name, storage_client, folder_name):
    all_ids = []
    blobs = storage_client.list_blobs(bucket_name, prefix = folder_name)
    for blob in blobs:
        if blob.name.endswith(".json") and blob.name.startswith("results"):  # Filter JSON files
            content = blob.download_as_text()
            try:
                data = json.loads(content)
                if isinstance(data, str):
                    data = json.loads(data)
                ids = list(data.keys())
                all_ids.extend(ids)
            except Exception as e:
                print(f"Error reading the json checkpoint {blob.name}\n{e}")
                sys.exit(0)
    print(f"Num ids processed {len(all_ids)}")
    return all_ids

if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument(
        "--cfg", "-c", type=str, help="Path to the config file", required=True
    )
    args = parser.parse_args() # load the script args
    cfg = Dynaconf(settings_files=[args.cfg]) # load the script config

    bucket_name = cfg.gcs.bucket_name
    shard = cfg.hf_dataset.shard # shard to be processed
    folder_name = f"shard_{shard}"
    gcs_credentials = cfg.gcs.credentials
    storage_client = storage.Client.from_service_account_json(gcs_credentials)
    bucket = storage_client.bucket(bucket_name)
    list_fun = partial(list_and_read_json_files, bucket_name, storage_client, folder_name)
    schedule.every(cfg.gcs.watch_freq).seconds.do(list_fun)
    print(f"Watching folder: {folder_name} in bucket: {bucket_name}")
    while True:
        schedule.run_pending()
        time.sleep(1)
