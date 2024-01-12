from langchain.vectorstores import FAISS
import os
import app.config.config as cfg
from app.core.vector_creator import VectorCreator
from app.core.vector_db_handler import VectorDBHandler
from app.core.llm_generator import LLMGenerator

from app.core.rag_manager import RAGManager
from app.core.state_db_manager import StateDBManager
import boto3
from botocore.exceptions import NoCredentialsError
gen_llm = LLMGenerator()

# import json
# from bs4 import BeautifulSoup


upsert_query = "INSERT INTO {table_name} (doc_name, summary, summary_vector) VALUES ('{doc_id}', '{summary}', '{vector}') ON CONFLICT (doc_name) DO UPDATE SET summary = EXCLUDED.summary, summary_vector = EXCLUDED.summary_vector;"
similar_seach_query = '''
    SELECT doc_name, summary, {table_name}.summary_vector <-> source_vector.summary_vector AS distance
    FROM {table_name},
        (SELECT summary_vector
        FROM {table_name}
        WHERE doc_name = '{doc_id}'
        LIMIT 1) AS source_vector
    WHERE {table_name}.doc_name != '{doc_id}' 
    ORDER BY distance 
    LIMIT 3;
'''

vc = VectorCreator()
# db = VectorDBHandler(vc.emb_model)

class SearchSimilarHandler:

    def __init__(self) -> None:
        self.vector_db_handler = FAISS.load_local(cfg.RFP_DB, vc.emb_model)

    
    def Upload_document_for_similarity_search(self, doc_id, doc_name):
        # VectorDBHandler.upload_documents('/home/user/LLM/dz/rfp'+'/'+doc_id, self.vector_db_handler)
        questions = SearchSimilarHandler.load_questions(cfg.CORE_QUERY)
        # document_id = {"document_id": doc_id}
        sum_vec = SearchSimilarHandler.get_summary_vector(self.vector_db_handler, doc_id, questions)
        SearchSimilarHandler.upsert_data(doc_name, sum_vec[0], sum_vec[1])
  


    @classmethod
    def upsert_data(cls, doc_id, summary, vector, state_db=None):
        query = upsert_query.format(doc_id = doc_id, summary=summary, vector=vector, table_name = cfg.PG_TABLE)
        # upsert_query = f'''
        #     INSERT INTO {cfg.PG_TABLE} (doc_name, summary, summary_vector)
        #     VALUES ('{doc_id}', '{summary}', '{vector}')
        #     ON CONFLICT (doc_name)  
        #     DO UPDATE SET summary = EXCLUDED.summary, summary_vector = EXCLUDED.summary_vector;
        # '''

        s_db = StateDBManager("postgresql://postgres:Test123@localhost", "test")
        s_db.execute_query(query)
        s_db.close()


    @classmethod
    def retrieve_document(cls, doc_id, query =None, state_db=None):
        if query is None:
            query = similar_seach_query.format(table_name = cfg.PG_TABLE, doc_id = doc_id)
        else:
            query = query

        similar_docs = []
        
        # sql_query = f'''
        #         SELECT doc_name, summary, {cfg.PG_TABLE}.summary_vector <-> source_vector.summary_vector AS distance
        #         FROM {cfg.PG_TABLE},
        #             (SELECT summary_vector
        #             FROM {cfg.PG_TABLE}
        #             WHERE doc_name = '{doc_id}'
        #             LIMIT 1) AS source_vector
        #         ORDER BY distance
        #         LIMIT 3;
        #     '''   
        state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')

        record = state_db.execute_query(query)
        state_db.close()
        if query != None:
            return record
        
        for row in record:
            similar_docs.append({"Document Name": row[0], "Summary": row[1], "Distance": row[2]})

        # print(similar_docs)
        return similar_docs





    @classmethod
    def load_questions(cls, summary):
        with open(summary, 'r') as file:
            questions = file.read().splitlines()
        return(questions)
    
    @classmethod
    def get_summary_vector(cls, db, doc_id, questions):
        summary = ''
        for question in questions:
            text = ''
            docs_and_scores = RAGManager.retrieve_similar_chunks(question, db, doc_id)
            for i,D in docs_and_scores:
                i = dict(i)
                text = text+' '+i['page_content']
            answer = RAGManager.generate_response(text, question, gen_llm)
            summary = summary+' '+answer
        summary = summary.replace("'", "''")
        vector = list(VectorCreator.get_summary_embedding(summary))
        return summary, vector
    
    def upload_folder_to_s3(self, local_folder_path, s3_bucket_name, s3_prefix=''):
        aws_access_key_id = cfg.AWS_ACCESS_KEY_ID
        aws_secret_access_key = cfg.AWS_SECRET_ACCESS_KEY

        s3 = boto3.client('s3', aws_access_key_id=aws_access_key_id,
                        aws_secret_access_key=aws_secret_access_key)

        try:
            for root, dirs, files in os.walk(local_folder_path):
                for file in files:
                    local_file_path = os.path.join(root, file)
                    s3_object_key = os.path.join(s3_prefix, os.path.relpath(local_file_path, local_folder_path))
                    print(s3_object_key)
                    
                    # Upload each file to S3
                    s3.upload_file(local_file_path, s3_bucket_name, s3_object_key)
                    print(f"Uploaded {local_file_path} to S3://{s3_bucket_name}/{s3_object_key}")

        except NoCredentialsError:
            print("Credentials not available")

