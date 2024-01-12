import os
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from datetime import datetime
# from app.core.state_db_manager import StateDBManager
from app.data_onboarding.reader import Reader


##### database query
# document_insert_query = "INSERT INTO document (document_name) VALUES ('{document_name}') ON CONFLICT (document_name) DO NOTHING;"
document_insert_query = "INSERT INTO document (document_name) SELECT '{document_name}' WHERE NOT EXISTS (SELECT 1 FROM document WHERE document_name = '{document_name}');"
document_id_query = "SELECT document_id FROM document WHERE document_name='{document_name}';"
file_insert_query = "INSERT INTO file (document_id, file_path, file_name, creation_date) VALUES ('{document_id}', '{doc}', '{file_name}', '{creation_date}');"
file_id_query = "SELECT file_id FROM file WHERE file_path='{doc}';"
file_insert_query_null = "INSERT INTO file (document_id, file_path, file_name, creation_date) VALUES (NULL, '{doc}', '{file_name}', '{creation_date}');"




#####Local import
import app.config.config as cfg
from app.core.vector_creator import VectorCreator

class VectorDBHandler:
    '''Functionality served
    Capability to configure vector database as per user’s choice (FAISS / others)
    Manage in memory and persistent storage of vectors
    Capability to upsert a new vector to vector database
    Search for similar vectors to given v
    ector
    Keep metadata around each vector which points to document, chunk and other information around the vector.
    '''
    def __init__(self, emb_model):
        if os.path.exists(cfg.VECTOR_DB):
            self.vector_db= FAISS.load_local(cfg.VECTOR_DB, emb_model)
        if os.path.exists(cfg.VECTOR_DB_ACC):
            self.vector_db_acc= FAISS.load_local(cfg.VECTOR_DB_ACC, emb_model)
        if os.path.exists(cfg.VECTOR_DB_ALM):
            self.vector_db_alm= FAISS.load_local(cfg.VECTOR_DB_ALM, emb_model)
        if os.path.exists(cfg.VECTOR_DB_CRE):
            self.vector_db_cre= FAISS.load_local(cfg.VECTOR_DB_CRE, emb_model)

    def upload_docs(self, doc_list, vc,state_db,vector_db_path, doc_label = None):
        for doc in doc_list:
            self.upload_doc(doc, vc,state_db, vector_db_path, doc_label)



    def upload_doc(self, doc, vc,state_db,vector_db_path, doc_label = None):
        file_index = doc.find(cfg.ARCHIVE_FOLDER_NAME)
        file_check = doc[file_index+1+len(cfg.ARCHIVE_FOLDER_NAME):]
        if doc_label is not None:
            document_name = None
            document_id = None
            index = int(doc.split('/')[-1].split('.')[0])
            print(index)
            file_name = doc_label[index]['doc_name']
            file_name = file_name.replace("'", "''")
            print(file_name)
            creation_date = datetime.today().date().strftime('%Y-%m-%d')
            # state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')
            query = file_insert_query_null.format(doc = doc, file_name = file_name, creation_date =creation_date)
            state_db.execute_query(query)
            query = file_id_query.format(doc = doc)
            file_id = state_db.execute_query(query)[0][0]
            print(file_id)

            if doc.lower().endswith(".pdf"):
                documents = Reader.pdf_splitter(doc)
                chunks = Reader.splitter(documents, document_name, file_name, creation_date, document_id,file_id, doc)
                extension_db = vc.create_embedding(chunks)

                if os.path.exists(vector_db_path):
                    self.vector_db_handler= FAISS.load_local(vector_db_path, vc.emb_model)
                    self.vector_db_handler.merge_from(extension_db)
                    self.vector_db_handler.save_local(vector_db_path)
                else:
                    extension_db.save_local(vector_db_path)            
        elif len(file_check.split('/'))>1:
            document_name = file_check.split('/')[0]
            print(document_name)
            file_name = file_check.split('/')[-1]
            creation_date = datetime.today().date().strftime('%Y-%m-%d')
            # state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')

            query = document_insert_query.format(document_name = document_name)
            state_db.execute_query(query)
            query = document_id_query.format(document_name = document_name)
            document_id = state_db.execute_query(query)[0][0]
            query = file_insert_query.format(document_id = document_id, doc = doc, file_name= file_name, creation_date = creation_date)
            state_db.execute_query(query)
            query = file_id_query.format(doc = doc)
            file_id = state_db.execute_query(query)[0][0]
        else:
            document_name = None
            document_id = None
            file_name = file_check.split('/')[-1]
            creation_date = datetime.today().date().strftime('%Y-%m-%d')
            # state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')
            query = file_insert_query_null.format(doc = doc, file_name = file_name, creation_date = creation_date)
            state_db.execute_query(query)
            query = file_id_query.format(doc=doc)
            file_id = state_db.execute_query(query)[0][0]
            print(file_id)

        if doc.lower().endswith(".pdf"):
            documents = Reader.pdf_splitter(doc)
            chunks = Reader.splitter(documents, document_name, file_name, creation_date, document_id,file_id, doc)
            extension_db = vc.create_embedding(chunks)

            if os.path.exists(vector_db_path):
                self.vector_db_handler= FAISS.load_local(vector_db_path, vc.emb_model)
                self.vector_db_handler.merge_from(extension_db)
                self.vector_db_handler.save_local(vector_db_path)
            else:
                extension_db.save_local(vector_db_path)

 