# Distributed Dataset Generation

## GCP setup using cluster management cli

### Client setup (machine that will manage the ray cluster)

1. Install ray

```bash
pip install -U ray[default]
```

2. Install google api client

```bash
pip install google-api-python-client
```

3. Install gcloud cli using this [link](https://cloud.google.com/sdk/docs/install#linux)

4. Login using gcloud `gcloud auth login`

5. Set the default credentials `gcloud auth application-default login`

6. Clone the ellm repo `git clone https://github.com/dataeaze-io/ellm.git`

7. Navigate to dataset_creation directory `cd ellm/model/dataset_creation`

8. Modify the `cluster-launcher-template.yaml` according to the requirements

9. Start the ray cluster

`ray up <your-cluster-config.yaml>`

7. Stop and delete the cluster 

`ray down <your-cluster-config.yaml>`

### Setup GCS storage

#### Create a Service Account (if you don't already have one)

```text
1. Go to GCP console and navigate to `IAM & admin menu`
2. Navigate to Service Accounts section
3. Click the "Create Service Account" button.
4. Provide a name and an optional description for the service account.
5. Click "Create and Continue".
6. Grant Roles to the Service Account: `Storage Admin`
7. Click "Continue".
8. Click "Done".
9. Locate the service account in the list and click the three-dot menu (⋮) next to the service account and select "Manage keys".
10. In the Keys section, click "Add Key" > "Create New Key".
11. Choose the key type as JSON and click "Create".
12. .json file containing the private key for the service account will be downloaded to your computer this file will be used by the script to upload the checkpoints to the bucket so save it. 
```
#### Create a bucket in GCS

1. Create a bucket with an appropriate name
2. Create folders inside your bucket for all the shards of your dataset the name of each folder should be shard_{shard_number}, so if your dataset has two shards then bucket will have two folders shard_0 and shard_1

### Run the job

1. Connect to head node using ssh
2. Clone the ellm repo `git clone https://github.com/dataeaze-io/ellm.git`
3. Navigate to dataset_creation directory `cd ellm/model/dataset_creation`
5. Modify/Fill the `cerebras_llama_70b_config_template.toml` according to the needs and credentials
6. Start the job using `RAY_ADDRESS='http://127.0.0.1:8265' ray job submit --working-dir . -- python main.py -c "cerebras_llama_70b_config_template.tom"`

## Manual setup

### Head node setup

### Install conda from miniforge if not already installed

```bash
curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
bash Miniforge3-$(uname)-$(uname -m).sh
```

### Create environment and install dependencies

```bash
conda create -n ray_cluster_env python=<your_python_version>
pip install ray==<your_ray_version>
pip install virtualenv
pip install datasets
```

> Note ray and python version should be same across head and all workers

### Open the ports

Check all the firewalls and make sure the following ports are opened: `6379, 8000, 8265, 8888, 10101, 10102, 10999`

### Start the cluster

```bash
ray start --head --verbose --dashboard-host 0.0.0.0 --num-cpus=1
```

### Start the data creation job

```bash
RAY_ADDRESS='http://127.0.0.1:8265' ray job submit --working-dir . -- python main.py -c "<config_file_path>" 
```

### Worker node setup

#### VPN setup

1. Download and install zerotier

```bash
curl -s https://install.zerotier.com | sudo bash
```
2. Join the dataeaze vpn

```bash
zerotier-cli join d3ecf5726df74848
```

3. install net-tools
```bash
sudo apt install net-tools
```

4. Send the mac address from the output of `ifconfig` command to the admin for approval, refer to the screenshot below to get the mac address

![ifconfig_sample](assets/ifconfig_sample.png)

#### Install conda from miniforge if not already installed

```bash
curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
bash Miniforge3-$(uname)-$(uname -m).sh
```

#### Create environment and install deps

```bash
conda create -n ray_cluster_env python=<head_node_python_version>
pip install ray==<head_node_ray_version>
pip install virtualenv
```

#### Install tmux

```bash
sudo apt install tmux
```

#### Open the ports

Check all the firewalls and make sure the following ports are opened: `6379, 8000, 8265, 8888, 10101, 10102, 10999`

If `sudo ufw status` is not inactive then run the following

```bash
sudo ufw allow from any to any port 6379,8000,8265,8888,10101,10102,10999 proto tcp
sudo ufw reload
```

#### Attach to the head node 

1. Start a tmux session 

```bash
tmux new -s ray_cluster
```
2. Activate the environment

```bash
conda activate ray_cluster_env
```

3. Join the cluster

```bash
ray start --address='<HEAD_NODE_IP>:6379' --block --num-cpus=1
```

