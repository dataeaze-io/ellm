from abc import ABC, abstractmethod
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
import importlib
import os

# import pickle
# import logging
# # import config
# import argparse
# import os
# import json
# import faiss
# import langchain
# from langchain.vectorstores import FAISS
# from langchain.text_splitter import RecursiveCharacterTextSplitter
# from langchain.document_loaders import PyPDFLoader, DirectoryLoader, TextLoader
# from langchain.embeddings import HuggingFaceEmbeddings
# from sentence_transformers import SentenceTransformer
# logging.getLogger().setLevel(logging.INFO)

# from backend import config as cfg

class AbstractVectorDB(ABC):
    
    @abstractmethod
    def load(self, **kwargs):
        pass
    
    # # @abstractmethod
    # # def retrieve_chunks(self, user_input: str):
    # #     pass
    # def create_index(self):
    #     pass
    
    # @abstractmethod
    # def insert_vector(self, vector_id, vector):
    #     pass
    
    # @abstractmethod
    # def search_similar_vectors(self, query_vector, k):
    #     pass
    
    # @abstractmethod
    # def retrieve_vector(self, vector_id):
    #     pass
    
    # @abstractmethod
    # def load_index(self, vector_id):
    #     pass
    
    


class FaissDB(AbstractVectorDB):  
    
    def load(self, **kwargs):
        db_path = kwargs["db_path"]
        embedding_model = kwargs["embedding_model"]
        vectordb = FAISS.load_local(db_path, embedding_model)
        return vectordb
    
    # def retrieve_chunks(self, user_input: str):
    #     docs_and_scores = self.vector_db.similarity_search_with_score(user_input, k=4)

#     def __init__(self, config, embedding_model):
        
#         self.config =  config
#         self.DB_FAISS_PATH = self.config.DB_FAISS_PATH
  
#         self.embedding_model = embedding_model
    
        
        
#         # self._index = faiss.read_index(index_path)
#         # print('FaissDB')
        
#     def create_chunks(
#             path: str,
#             chunk_size: int = 500,
#             chunk_overlap: int = 50,
#             save: bool = True,
#             save_path: str = None
#             ):

#         if not os.path.exists(path): 
#             raise Exception(f"Path {path} doesn't exist")

#         loader = DirectoryLoader(
#             path,
#             glob = '**/*.pdf',
#             loader_cls=PyPDFLoader,
#             show_progress=True,
#             use_multithreading=True,
#             silent_errors=True
#             )

#         logging.info("Splitting the documents in pages")
#         pages = loader.load()
#         logging.info("Page splitting done")


#         logging.info("Splitting the pages into smaller chunks")
#         text_splitter = RecursiveCharacterTextSplitter(
#         chunk_size = chunk_size,
#         chunk_overlap = chunk_overlap
#         )
#         chunks = text_splitter.split_documents(pages)
#         logging.info("Chunking done!!")

#         # Storing extra metadata
#         # Storing the metadata
#         unique_docs = []
#         chunk_number = 0
#         for ind, chunk in enumerate(chunks):
#             chunk_text = chunk.page_content
#             doc_name = os.path.basename(chunk.metadata['source'])
#             doc_name = os.path.splitext(doc_name)[0]
#             page_num = chunk.metadata['page']
#             chunk_length = len(chunk_text)
#             if doc_name not in unique_docs:
#                 unique_docs.append(doc_name)
#                 chunk_number = 0
#                 chunk_start = 0

#                 chunk_info = {
#                     # 'text' : chunk_text,
#                     'doc_name' : doc_name,
#                     'page_num' : page_num,
#                     'chunk_num' : chunk_number,
#                     'chunk_start' : chunk_start,
#                     'chunk_length' : chunk_length
#                 }
#                 chunks[ind].metadata = chunk_info
#                 chunk_number += 1
#                 chunk_start += (chunk_length + 1)

#         if save_path:
#             if not os.path.exists(save_path):
#                 os.makedirs(save_path)
#                 chunk_path = os.path.join(save_path, 'chunks.pkl')
#                 with open(chunk_path, 'wb') as f:
#                     # file_chunks = open(chunk_path, 'wb')
#                     pickle.dump(chunks, f)
#                     logging.info(f"Saved the documents at {save_path}")
#         elif save:
#             with open('./chunks.pkl', 'wb') as f:
#                 pickle.dump(chunks, f)
#                 logging.info(f"Saving the documents at {os.getcwd()}")
#         else: 
#             pass
        
#         return chunks

#     def create_index(self,
#         # Implementation for creating an index in langchain Faiss
#             chunks: list = None,
#             emb_model_name: str = 'sentence-transformers/all-minilm-l6-v2',
#             index_type = 'indexflatl2',
#             save_path: str = None
#             ):

#         if not chunks:
#             raise Exception("Please provide chunks to create the index")
#         elif isinstance(chunks[0], langchain.schema.document.Document):
#             chunk_texts = [i.page_content for i in chunks]
#         else:
#             chunk_texts = chunks
#         if not save_path: 
#             raise Exception("Please provide a path to save the index eg. save_path = /content/path_to_index")
#         if not os.path.exists(save_path): 
#             os.makedirs(save_path)
            
#         # Check if index already exists
#         index_path = os.path.join(save_path, 'index.faiss')
#         if os.path.exists(index_path):
#             print("Index already exists. Loading existing index...")
#             index = faiss.read_index(index_path)
#             return index
        
#         # For new index....
#         # Converting chunks to vectors
#         logging.info("Creating chunk vectors")
#         model = SentenceTransformer(emb_model_name)
#         chunk_vectors = model.encode(chunk_texts)
#         logging.info("Chunk vectors created")

#         dimension = chunk_vectors.shape[1]
#         if index_type == 'IndexFlatL2': 
#             index = eval(f'faiss.{index_type}')(dimension)
#         elif index_type == 'IndexHNSWFlat': 
#             index = eval(f'faiss.{index_type}')(dimension, dimension//4)
#         else: 
#             pass
#         # index = faiss.IndexLSH(384, 384*4)
#         # index = index_factory(384, 'IMI2x9')

#         if index.is_trained: 
#             logging.info("Index is trained")
#         else:
#             logging.info("Training the index")
#             index.train()
#             logging.info("Index is trained")

#         logging.info("Creating the index")
#         index.add(chunk_vectors)
#         logging.info("Index created")

#         if save_path:
#             index_path = os.path.join(save_path, 'index.faiss')
#             faiss.write_index(index, index_path)
#             logging.info("Index saved at {index_path}")
#         else: 
#             logging.info("Index not saved")

#         index_info = {
#             'index_type' : index_type,
#             'emb_model_name' : emb_model_name,
#             'index_dim' : dimension
#         }

#         info_path = os.path.join(save_path, 'index_info.json')
#         with open(info_path, "w") as outfile:
#             json.dump(index_info, outfile)

#         return index

#     def insert_vector(self, vector_id, vector):
#         pass
    
#     def search_similar_vectors(self, **kwargs):
#         question = kwargs["question"]
#         vector_db = kwargs["vector_db"]
#         reference = kwargs["reference"]
#         if reference is None:
#             docs_and_scores = vector_db.similarity_search_with_score(question, k=4)
#         else:

#             docs_and_scores = vector_db.similarity_search_with_score(question, filter= reference, k=4, fetch_k=1500)
#             print(len(docs_and_scores))

#         return(docs_and_scores)
    
#     def retrieve_vector(self):
#         return self.vectordb.as_retriever(search_kwargs={"k": 5}, return_source_documents=self.config.RETURN_SOURCE_DOCUMENTS)

    
#     def load_index(self):
#         # print("faiss_db")
#         self.vectordb = FAISS.load_local(self.DB_FAISS_PATH, self.embedding_model)
#         return self.vectordb
    
#     # def as_retriever(self):
#     #     return self.vectordb.as_retriever(search_kwargs={"k": 5}, return_source_documents=self.config.RETURN_SOURCE_DOCUMENTS)
    
# class AzureSearchVectorDatabase(AbstractVectorDB):
#     def __init__(self,AzureSearchClient):
#         self.azure_search_client = AzureSearchClient()

#         # Create AzureSearchVectorDatabase instance
#         self.azure_db = AzureSearchVectorDatabase(self.azure_search_client)

#     def create_index(self):
#         # Implementation for creating an index in Azure Search
#         self.azure_db.create_index()

#     def insert_vector(self, vector_id, vector):
#         # Implementation for inserting a vector into Azure Search
#         self.azure_db.insert_vector(vector_id, vector)
    
#     def search_similar_vectors(self, query_vector, k):
#         # Implementation for searching similar vectors using Azure Search
#         similar_vectors = self.azure_db.search_similar_vectors(query_vector, k=2)
#         return similar_vectors
    
#     def retrieve_vector(self):
#         retrieved_vector = self.azure_db.retrieve_vector()
#         return retrieved_vector
    
#     def load_index(self):
#         # print("faiss_db")
#         pass
    

class DZVectorDatabaseHandler():
    
    def __init__(self, config):        
        self.vector_database = str(config.VECTOR_DB)
        self.vectordb = getattr(importlib.import_module(__name__), self.vector_database)
        self._driver = self.vectordb()
              
    def load(self, **kwargs):
        return self._driver.load(**kwargs)
    # def load_index(self):
    #     # print("dz_vector_db")
    #     return self._driver.load_index()
    
    # def retrieve_vector(self):
    #     return self._driver.retrieve_vector()
    
# # # # print(os.getcwd())
# embedding_model = HuggingFaceEmbeddings(model_name=cfg.EMB_MODEL_NAME)
# vector_db = DZVectorDatabaseHandler(cfg,embedding_model)
# p = vector_db.load_index()
# q = p.load()
# print(f"obj:{p}")
# print("......")
# print(p.load())
# print("......")
# print(p.load().as_retriever())
# print("......")
# print(q.as_retriever())
# print("......")
# # # p = vector_db.load()



