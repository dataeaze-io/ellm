# ---------- model api selection ------------
MODEL_API = "ChatOpenAI"
# MODEL_API = "VLLM"
# MODEL_API = "TGI"


# ---------- model selection -----------
MODEL_PATH = "gpt-3.5-turbo-16k"
# MODEL_PATH = "meta-llama/Llama-2-7b-chat-hf"

# ---------- serve url selection -----------
# SERVE_URL = 'https://mighty-maps-remain.loca.lt'
SERVE_URL = "http://104.197.93.30:3010/"


# ---------- API tokens ------------
OPEANAI_KEY = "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"
HF_TOKEN = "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"


# ---------- vector database paths ----------
DB_FAISS_PATH = "/home/atharva_inamdar/vectorstore/db_500_50"
FAISS_INDEX_PATH = "/home/atharva_inamdar/faiss_index_12000"
CUSTOM_ACC_PATH = "/home/atharva_inamdar/custom_index/Accounting Standard"
CUSTOM_ASSET_PATH = "/home/atharva_inamdar/custom_index/Asset Liability Management"
CUSTOM_CREDIT_PATH = "/home/atharva_inamdar/custom_index/Credit card"
CUSTOM_DER_PATH = "/home/atharva_inamdar/custom_index/Derivatives"
CUSTOM_DIS_PATH = "/home/atharva_inamdar/custom_index/Disclosures"
CUSTOM_FIN_PATH = "/home/atharva_inamdar/custom_index/Financial statements"
CUSTOM_REP_PATH = "/home/atharva_inamdar/custom_index/Repo Transactions"
CUSTOM_SEBI_PATH = "/home/atharva_inamdar/sebi_circulars/sebi_index"

# ----------- Vector database ----------
DATA_PATH = "data/"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
EMB_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
VECTOR_COUNT = 2
RETURN_SOURCE_DOCUMENTS = True

#--------db details--------

DB_URL="postgresql://postgres:postgresPass@35.192.113.126"

Table_name="bankereaze"