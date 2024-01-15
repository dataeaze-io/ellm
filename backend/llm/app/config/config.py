VEC_MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
GPT_MODEL = "gpt-3.5-turbo-16k"
GEN_MODEL = 'ChatOpenAI'
OPENAI_API_KEY = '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'
CHUNK_SIZE = 2500
CHUNK_OVERLAP = 250
# NO_CHUNKS = 3
CHECKLIST_QUESTIONS = '/home/user/LLM/RFP_QA/que.txt'
CLASSIFICATION_VEC_PKL = '/home/user/LLM/classification/TFIDF.pickle'
CLASSIFIER_PKL = '/home/user/LLM/classification/TFIDF_catboost.pickle'
CORE_QUERY = "/home/user/LLM/RFP_QA/class/RFP_summary.txt"
AWS_ACCESS_KEY_ID= 'AKIATXE7IRNSQV3XONXV'
AWS_SECRET_ACCESS_KEY = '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'
BUCKET_NAME = 'dataeaze-intern-space'
S3_PREFIX = 'support_espressif'
COLUMN_NAME = '/home/user/LLM/RFP_QA/ccc.json'
CSV_FILE = '/home/user/LLM/RFP_QA/test001.csv'
PG_TABLE = 'rfptest1'
S3_TEMP_FILES = '/home/user/LLM/RFP_QA/class/s3_doc_analyzer'
DB_PARAM = {
    "host": "34.222.43.219",
    "database": "doc_analyzer",
    "user": "postgres",
    "password": "dataeaze",  
    "port": 5432,}

VECTOR_DB =  '/home/user/LLM/dz/compliance_db'#'/home/user/LLM/dz/faiss_index_12000'#'/home/user/LLM/dz/db'
VECTOR_DB_ACC =  '/home/user/LLM/dz/compliance_db'
VECTOR_DB_CRE =  '/home/user/LLM/dz/compliance_db'
VECTOR_DB_ALM =  '/home/user/LLM/dz/compliance_db'
RFP_DB = '/home/user/LLM/dz/rfp_test_db'
S3_MOUNT = '/home/user/LLM/dz/support_mount'
SAVE_PATH = '/home/user/LLM/www/html/test'
ARCHIVE_FOLDER_NAME = 'compliance_archive'

MODEL_API = "ChatOpenAI"
ORG_ID = "org-EF2WIoQvY7Pt3k0ejIZzUQCS"
