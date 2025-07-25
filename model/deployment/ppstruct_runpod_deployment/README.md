# Worker Basic

This is a serverless worker example for serving ppstructv3 pipeline from paddle paddle. You can use the provided code to build a Docker image and deploy it as a serverless endpoint. When a request is sent to the endpoint, a worker spins up and executes the ppstruct_handler.py script.

## To test this code locally:

```
# 1. Create a Python virtual environment

# 2. Install the paddle/paddle with gpu compatibility and paddleocr python package following this [guide](https://paddlepaddle.github.io/PaddleOCR/latest/en/quick_start.html#1-install-paddlepaddle)

# 3. Install the RunPod SDK
pip install runpod

# 4. Run your script locally, the script will automatically read test_input.json as input, passing it to the handler function as an event
python ppstruct_handler.py

```

## Build and Push Docker Image to a Container Registry (e.g., Docker Hub)

```
# Build docker image
docker build -t your-dockerhub-username/your-image-name:v1.0.0 --platform linux/amd64 .

# Push docker image to docker hub
docker push your-dockerhub-username/your-image-name:v1.0.0
```
