# ---------- model api selection ------------
# MODEL_API = "VLLM"
MODEL_API = "ChatOpenAI"


# ---------- model selection -----------
# MODEL_PATH = "meta-llama/Llama-2-7b-chat-hf"
MODEL_PATH = "gpt-3.5-turbo-16k"


# ---------- API tokens ------------
OPEANAI_KEY = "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"
HF_TOKEN = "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"


# ---------- vector database paths ----------
DB_FAISS_PATH = "vectorstore/db_500_50"
FAISS_INDEX_PATH = "/home/atharva_inamdar/faiss_index_12000"
ACC_PATH = "/home/atharva_inamdar/bankereaze/backend/venv/dbs/Accounting Standard"
CR_PATH = "/home/atharva_inamdar/bankereaze/backend/venv/dbs/Capital regulations"
IP_PATH = "/home/atharva_inamdar/bankereaze/backend/venv/dbs/Investment Portfolio"
CUSTOM_ACC_PATH = "/home/atharva_inamdar/custom_index/Accounting Standard"
CUSTOM_ASSET_PATH = "/home/atharva_inamdar/custom_index/Asset Liability Management"
CUSTOM_CREDIT_PATH = "/home/atharva_inamdar/custom_index/Credit card"
CUSTOM_DER_PATH = "/home/atharva_inamdar/custom_index/Derivatives"
CUSTOM_DIS_PATH = "/home/atharva_inamdar/custom_index/Disclosures"
CUSTOM_FIN_PATH = "/home/atharva_inamdar/custom_index/Financial statements"
CUSTOM_REP_PATH = "/home/atharva_inamdar/custom_index/Repo Transactions"

# ----------- Vector database ----------
DATA_PATH = "data/"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
EMB_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
VECTOR_COUNT = 2
RETURN_SOURCE_DOCUMENTS = True
