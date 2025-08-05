#!/bin/bash

# Configuration variables
BASE_MODEL_PATH="meta-llama/Llama-3.2-3B-Instruct"
GPU_MEMORY_UTILIZATION=0.9
MAX_SEQ_LEN=8192
regllm_checklist_model="dataeaze/RegLLM-v2-ChecklistPointsExtractor-Llama-3.2-3B-adapter"
regllm_audit_model="dataeaze/RegLLM-v2-AuditStepsExtractor-Llama-3.2-3B-adapter"
regllm_span_model="dataeaze/RegLLM-v2-ChecklistPointsSpanExtractor-Llama-3.2-3B-adapter"

# Automatically detect the server's IP address
SERVER_IP=$(hostname -I | awk '{print $1}')
SERVER_PORT=8001

# Check if IP detection failed
if [ -z "$SERVER_IP" ]; then
    echo "Error: Could not auto-detect IP address. Please check network configuration."
    exit 1
fi

echo "Detected server IP: ${SERVER_IP}"

# Enable runtime LoRA updating
export VLLM_ALLOW_RUNTIME_LORA_UPDATING=True

echo "Starting vLLM server with external access..."
vllm serve "${BASE_MODEL_PATH}" \
    --host 0.0.0.0 \
    --port ${SERVER_PORT} \
    --gpu-memory-utilization ${GPU_MEMORY_UTILIZATION} \
    --enable-lora \
    --max-lora-rank 128 \
    --max-loras 3 \
    --max-model-len ${MAX_SEQ_LEN} \
    -O3 &

VLLM_PID=$!
echo "vLLM server started with PID: ${VLLM_PID}"
echo "Server accessible at: http://${SERVER_IP}:${SERVER_PORT}"

# Wait for server to start up
sleep 30

check_server() {
    curl -s http://localhost:${SERVER_PORT}/health > /dev/null 2>&1
    return $?
}

echo "Checking server status..."
while ! check_server; do
    echo "Server not ready yet, waiting..."
    sleep 10
done

echo "Server is ready! Loading adapters..."

# Load the first adapter
echo "Loading regllm_checklist adapter..."
curl -X POST http://localhost:${SERVER_PORT}/v1/load_lora_adapter \
-H "Content-Type: application/json" \
-d "{
    \"lora_name\": \"regllm_checklist\",
    \"lora_path\": \"${regllm_checklist_model}\"
}"
echo ""

# Load the second adapter
echo "Loading regllm_audit adapter..."
curl -X POST http://localhost:${SERVER_PORT}/v1/load_lora_adapter \
-H "Content-Type: application/json" \
-d "{
    \"lora_name\": \"regllm_audit\",
    \"lora_path\": \"${regllm_audit_model}\"
}"
echo ""

# Load the third adapter
echo "Loading regllm_span adapter..."
curl -X POST http://localhost:${SERVER_PORT}/v1/load_lora_adapter \
-H "Content-Type: application/json" \
-d "{
    \"lora_name\": \"regllm_span\",
    \"lora_path\": \"${regllm_span_model}\"
}"
echo ""

echo "All adapters loaded successfully!"
echo "Server is ready for inference:"
echo "- Base model: ${BASE_MODEL_PATH}"
echo "- regllm_checklist: ${regllm_checklist_model}"
echo "- regllm_audit: ${regllm_audit_model}"
echo "- regllm_span: ${regllm_span_model}"

echo ""
echo "Example request for checklist adapter:"
echo "curl -X POST http://${SERVER_IP}:${SERVER_PORT}/v1/chat/completions -H 'Content-Type: application/json' -d '{\"model\": \"regllm_checklist\", \"messages\": [...]}'"
echo ""
echo "To stop the server, run: kill ${VLLM_PID}"

wait $VLLM_PID
