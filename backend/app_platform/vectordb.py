import faiss
from pathlib import Path
import pickle
from langchain_community.vectorstores import FAISS
from abc import ABC, abstractmethod
import importlib

class AbstractVectorDB(ABC):
         
    @abstractmethod
    def retrieve(self):
        pass
    
    @abstractmethod
    def query_similarity_search_with_score(self):
        pass
    
    
class FaissVectorDB(AbstractVectorDB,FAISS):
    
    def __init__(self,folder_path,embeddings):

        self.folder_path = folder_path
        path = Path(self.folder_path)
        index_name = 'index'
        index = faiss.read_index(
            str(path / "{index_name}.faiss".format(index_name=index_name)))
        
        with open(path / "{index_name}.pkl".format(index_name=index_name), "rb") as f:
            docstore, index_to_docstore_id = pickle.load(f)

        super().__init__(embeddings, index, docstore, index_to_docstore_id)
        
    def retrieve(self,k):
        return self.as_retriever(search_kwargs={"k": k}, return_source_documents=True)
        
    def query_similarity_search_with_score(self,query,k: int = 4):
        docs = self.similarity_search_with_score(query,k)
        return docs
    
    
        




def DzVectorDatabase(config,embedding):
    folder_path = config['DATA']['global_retriever']
    vector_database = str(config['VECTOR']['VECTOR_DB_CLASS_NAME'])
    vectordb = getattr(importlib.import_module(__name__), vector_database)
    driver = vectordb(folder_path,embedding)
    return driver
    

# class DZVectorDatabaseHandler():
    
#     def __init__(self, config,embedding):        
#         self.vector_database = str(config.VECTOR_DB)
#         self.vectordb = getattr(importlib.import_module(__name__), self.vector_database)
#         self._driver = self.vectordb(config,embedding)
              
#     def retrieve(self,k):
#             return self._driver.retrieve(self,k)




