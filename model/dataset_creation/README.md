# Distributed Dataset Generation

## Head node setup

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

## Worker node setup

### VPN setup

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

### Install conda from miniforge if not already installed

```bash
curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
bash Miniforge3-$(uname)-$(uname -m).sh
```

### Create environment and install deps

```bash
conda create -n ray_cluster_env python=<head_node_python_version>
pip install ray==<head_node_ray_version>
pip install virtualenv
```

### Install tmux

```bash
sudo apt install tmux
```

### Open the ports

Check all the firewalls and make sure the following ports are opened: `6379, 8000, 8265, 8888, 10101, 10102, 10999`

If `sudo ufw status` is not inactive then run the following

```bash
sudo ufw allow from any to any port 6379,8000,8265,8888,10101,10102,10999 proto tcp
sudo ufw reload
```

### Attach to the head node 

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

