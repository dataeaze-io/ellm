from abc import ABC, abstractmethod
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
import importlib
import os


class AbstractVectorDB(ABC):
    
    @abstractmethod
    def load(self, **kwargs):
        pass
    
    # @abstractmethod
    # def retrieve_chunks(self, user_input: str):
    #     pass


class FaissDB(AbstractVectorDB):  
    
    def load(self, **kwargs):
        db_path = kwargs["db_path"]
        embedding_model = kwargs["embedding_model"]
        vectordb = FAISS.load_local(db_path, embedding_model)
        return vectordb
    
    # def retrieve_chunks(self, user_input: str):
    #     docs_and_scores = self.vector_db.similarity_search_with_score(user_input, k=4)

    

class DZVectorDatabaseHandler():
    
    def __init__(self, config):        
        self.vector_database = str(config.VECTOR_DB)
        self.vectordb = getattr(importlib.import_module(__name__), self.vector_database)
        self._driver = self.vectordb()
              
    def load(self, **kwargs):
        return self._driver.load(**kwargs)
    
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



