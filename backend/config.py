#----------Domain ------------
Domain = 'Complieaze'

#----------- Platform --------------
SERVICE = 'Azure'

#----------- RDBMS-Database ------------
RDBMS_DB = 'POSTGRE'
DB_URL="postgresql://postgres:postgresPass@35.192.113.126"
Table_name="bankereaze"

#----------- Vector-Database --------
VECTOR_DB = 'Faiss'

DATA_PATH = "data/"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
VECTOR_COUNT = 2
RETURN_SOURCE_DOCUMENTS = True

DB_FAISS_PATH = "/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze_data/vectorstore/db_500_50"
FAISS_INDEX_PATH = "../../bankereaze_data/faiss_index_12000"
CUSTOM_ACC_PATH = "../../bankereaze_data/custom_index/Accounting Standard"
CUSTOM_ASSET_PATH = "../../bankereaze_data/custom_index/Asset Liability Management"
CUSTOM_CREDIT_PATH = "../../bankereaze_data/custom_index/Credit card"
CUSTOM_DER_PATH = "../../bankereaze_data/custom_index/Derivatives"
CUSTOM_DIS_PATH = "../../bankereaze_data/custom_index/Disclosures"
CUSTOM_FIN_PATH = "../../bankereaze_data/custom_index/Financial statements"
CUSTOM_REP_PATH = "../../bankereaze_data/custom_index/Repo Transactions"
CUSTOM_SEBI_PATH = "../../bankereaze_data/sebi_circulars/sebi_index"

#------------Graph-Database -----------
GRAPH_DB = 'Neo4j'
NEO4J_USERNAME = "neo4j"
NEO4J_PASSWORD = "cr3lwNe4jOp-GAJ5_4tczb1oEAxtt2WCF6URxI-MVhM"
NEO4J_URI = "neo4j+s://39c77bb7.databases.neo4j.io"

#----------- Generator -------------
FRAMEWORK = 'LangChain'
MODEL_API = "ChatOpenAI"
MODEL_PATH = "gpt-4-vision-preview"
OPENAI_KEY = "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"
ORG_ID = "org-EF2WIoQvY7Pt3k0ejIZzUQCS"
TEMPERATURE = 0.01

#----------- Text-Embedder ------------
EMBEDDER = 'Huggingface'
HF_TOKEN = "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"
EMB_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


#......................
#  "framework_name":"LangChain",
#                      "model_api":"ChatOpenAI",
#                      "model_name": "gpt-3.5-turbo-16k",
#                      "temperature": 0.01,
#                      "openai_api_key": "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",
#                      "max_tokens": 512,


# ---------- model api selection ------------
# MODEL_API = "ChatOpenAI"
# MODEL_API = "VLLM"
# MODEL_API = "TGI"
# MODEL_API = "BEDROCK"

# ---------- model selection -----------
# MODEL_PATH = "gpt-4-1106-preview"
# MODEL_PATH = "gpt-4-vision-preview"
# MODEL_PATH = "gpt-3.5-turbo-16k"
# MODEL_PATH = "meta-llama/Llama-2-7b-chat-hf"
# MODEL_PATH = "anthropic.claude-v2"

# ---------- serve url selection -----------
# SERVE_URL = 'https://mighty-maps-remain.loca.lt'
SERVE_URL = "http://104.197.93.30:3010/"


# ---------- API tokens ------------
# OPEANAI_KEY = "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"
# HF_TOKEN = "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"
# OPENAI_KEY = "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"
# ORG_ID = "org-EF2WIoQvY7Pt3k0ejIZzUQCS"


# ---------- vector database paths ----------

# DB_FAISS_PATH = "/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze_data/vectorstore/db_500_50"
# FAISS_INDEX_PATH = "../../bankereaze_data/faiss_index_12000"
# CUSTOM_ACC_PATH = "../../bankereaze_data/custom_index/Accounting Standard"
# CUSTOM_ASSET_PATH = "../../bankereaze_data/custom_index/Asset Liability Management"
# CUSTOM_CREDIT_PATH = "../../bankereaze_data/custom_index/Credit card"
# CUSTOM_DER_PATH = "../../bankereaze_data/custom_index/Derivatives"
# CUSTOM_DIS_PATH = "../../bankereaze_data/custom_index/Disclosures"
# CUSTOM_FIN_PATH = "../../bankereaze_data/custom_index/Financial statements"
# CUSTOM_REP_PATH = "../../bankereaze_data/custom_index/Repo Transactions"
# CUSTOM_SEBI_PATH = "../../bankereaze_data/sebi_circulars/sebi_index"


# ----------- Vector database ----------
# DATA_PATH = "data/"
# CHUNK_SIZE = 500
# CHUNK_OVERLAP = 50
# EMB_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
# VECTOR_COUNT = 2
# RETURN_SOURCE_DOCUMENTS = True

#--------db details--------

# DB_URL="postgresql://postgres:postgresPass@35.192.113.126"

# Table_name="bankereaze"
# ----------- Neo4j database credentials ----------
# NEO4J_USERNAME = "neo4j"

# Tony's creds
# NEO4J_PASSWORD = "s6xUkdBDQlk8MfhR_FAMGvo3fbUEy4Q27AHasZLIHEg"
# NEO4J_URI = "neo4j+s://caf75088.databases.neo4j.io"

# Nayan's creds
# NEO4J_PASSWORD = "cr3lwNe4jOp-GAJ5_4tczb1oEAxtt2WCF6URxI-MVhM"
# NEO4J_URI = "neo4j+s://39c77bb7.databases.neo4j.io"

#---------------Metadata Path-----------------------------

PROJECT_FOLDER_PATH = "../../bankereaze"
CSV_PATH = "/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze_data/data.csv" 
PDF_PATH = "/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze_data/pdf"
SEBI_PDF_PATH = "/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze_data/sebi_circulars/pdf"
# DOMAIN_NAME = "https://complieaze.ai"
DOMAIN_NAME = "https://0.0.0.0"
CIRCULAR_FILE_PATH = "/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze_data/circular_file_final.csv"

#---------------Web sever Path-----------------------------
WEB_SERVER_PATH = "/opt/homebrew/var/www"
