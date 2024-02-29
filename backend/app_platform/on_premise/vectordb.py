from backend.app_platform.core.vectordb import AbstractVectorDB
from langchain_community.vectorstores import FAISS
from pathlib import Path
import faiss
import pickle

class DzFaiss(AbstractVectorDB,FAISS):
    
    def __init__(self,config,embeddings):
        
        index_name = config['VECTOR']["INDEX_NAME"]
        self.folder_path = config['VECTOR']['INDEX_PATH']
        path = Path(self.folder_path)
        
        index = faiss.read_index(
            str(path / "{index_name}.faiss".format(index_name=index_name)))
        
        with open(path / "{index_name}.pkl".format(index_name=index_name), "rb") as f:
            docstore, index_to_docstore_id = pickle.load(f)

        super().__init__(embeddings, index, docstore, index_to_docstore_id)
        
    def query_similarity_search_with_score(self,query,k: int = 4):
        docs = self.similarity_search_with_score(query,k)
        return docs