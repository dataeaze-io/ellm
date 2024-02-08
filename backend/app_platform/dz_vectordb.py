from abc import ABC, abstractmethod
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
import importlib
import os

# from backend import config as cfg

class AbstractVectorDB(ABC):
    
    @abstractmethod
    def load(self):
        pass


class FaissDB(AbstractVectorDB):  
    
    def __init__(self, config, embedding_model):
        
        self.config =  config
        self.DB_FAISS_PATH = self.config.DB_FAISS_PATH
  
        self.embedding_model = embedding_model
    
        self.vectordb = FAISS.load_local(self.DB_FAISS_PATH, self.embedding_model)
        
        # self._index = faiss.read_index(index_path)
        # print('FaissDB')
    
    def load(self):
        # print("faiss_db")
        return self.vectordb
    
    def as_retriever(self):
        return self.vectordb.as_retriever(search_kwargs={"k": 5}, return_source_documents=self.config.RETURN_SOURCE_DOCUMENTS)
    
class DZVectorDatabaseHandler():
    
    def __init__(self, config,dz_embedding_model):
        
        self._embedding_model = dz_embedding_model
        
        self.vector_database = str(config.VECTOR_DB).capitalize() + 'DB'
        self.vectordb = getattr(importlib.import_module(__name__), self.vector_database)
        self._driver = self.vectordb(config,self._embedding_model)
              
    def load(self):
        # print("dz_vector_db")
        return self._driver.load()
    
# # # # print(os.getcwd())
# embedding_model = HuggingFaceEmbeddings(model_name=cfg.EMB_MODEL_NAME)
# vector_db = DZVectorDB(cfg,embedding_model)
# p = vector_db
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



