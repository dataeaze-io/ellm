import argparse
import sys
import subprocess

from dynaconf import Dynaconf
from huggingface_hub import snapshot_download

parser = argparse.ArgumentParser()
parser.add_argument("-c", "--config", type = str, required=True)
args = parser.parse_args()

config = Dynaconf(settings_files=[args.config])
models = config.models
generation_config = config.generation_config
max_model_len = generation_config.get('max-model-len')
max_num_seqs = config.serve_config.get('max-num-seqs')
max_gpu_utilization = config.serve_config.get('max-gpu-utilization')
base_model = models.base_model
adapter_path_map = {}
for adapter_name, adapter_path in models.items():
    print(adapter_name, adapter_path)
    if adapter_name != "base-model":
        downloaded_adapter_weights_path = snapshot_download(adapter_path, token=config.CREDENTIALS.HF_TOKEN)
        adapter_path_map[adapter_name] = downloaded_adapter_weights_path

if len(adapter_path_map) != 0:
    enable_lora = True
else:
    enable_lora = False

adapter_models_str = [f"{i}={j}" for i,j in adapter_path_map.items()]
adapter_models_str = " ".join(adapter_models_str)
if enable_lora:
    vllm_serve_command = f"vllm serve {base_model} --enable-lora --max-model-len {max_model_len} --port {config.serve_config.port} --lora-modules {adapter_models_str} --max-num-seqs {max_num_seqs} --gpu-memory-utilization {max_gpu_utilization}"
else:
    vllm_serve_command = f"vllm serve {base_model} --max-model-len {max_model_len} --port {config.serve_config.port}"

# subprocess.run(vllm_serve_command, shell = True, stdout = subprocess.PIPE, text = True, check = True, stderr = subprocess.PIPE)
process = subprocess.Popen(
    vllm_serve_command,
    shell=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)
# Then capture and log the output
for line in process.stdout:
    line = line.rstrip()
    print(line)  
    sys.stdout.flush() 