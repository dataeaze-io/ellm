from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
import os
from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
#local import
import app.config.config as cfg

from sentence_transformers import SentenceTransformer
import app.config.config as cfg
from app.core.vector_creator import VectorCreator
import os
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from datetime import datetime
# from app.core.state_db_manager import StateDBManager
from app.data_onboarding.reader import Reader
vc = VectorCreator()

# file_insert_query = "INSERT INTO file (document_id, file_path, file_name, creation_date) VALUES ('{document_id}', '{doc}', '{file_name}', '{creation_date}');"
file_id_query = "SELECT file_id FROM {table_name} WHERE file_path='{doc}';"
file_insert_query_null = "INSERT INTO {table_name} (document_id, file_path, file_name, creation_date) VALUES (NULL, '{doc}', '{file_name}', '{creation_date}');"


class IssueHandler:

    def __init__(self, vector_db) -> None:
        if os.path.exists(vector_db):
            self.vector_db = FAISS.load_local(vector_db, vc.emb_model)

    def upload_jsons(self, doc_list, vc,state_db,vector_db_path, jq_schema, table_name):
        for doc in doc_list:
            self.upload_json(doc, vc,state_db, vector_db_path, jq_schema, table_name)

    def upload_json(self, doc, vc,state_db,vector_db_path, jq_schema, table_name):
        file_index = doc.find(cfg.ARCHIVE_FOLDER_NAME)
        file_check = doc[file_index+1+len(cfg.ARCHIVE_FOLDER_NAME):]
        document_name = None
        document_id = None
        file_name = file_check.split('/')[-1]
        creation_date = datetime.today().date().strftime('%Y-%m-%d')
        # state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')
        query = file_insert_query_null.format(doc = doc, file_name = file_name, creation_date = creation_date, table_name = table_name)
        state_db.execute_query(query)
        query = file_id_query.format(doc=doc, table_name=table_name)
        file_id = state_db.execute_query(query)[0][0]
        print(file_id)

        if doc.lower().endswith(".json"):
            documents = Reader.json_reader(doc, jq_schema)
            chunks = Reader.splitter(documents, document_name, file_name, creation_date, document_id,file_id, doc)
            extension_db = vc.create_embedding(chunks)

            if os.path.exists(vector_db_path):
                self.vector_db= FAISS.load_local(vector_db_path, vc.emb_model)
                self.vector_db.merge_from(extension_db)
                self.vector_db.save_local(vector_db_path)
            else:
                extension_db.save_local(vector_db_path)



