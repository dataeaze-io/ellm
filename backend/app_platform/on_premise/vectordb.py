from backend.core.vectordb import AbstractVectorDB
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.vectorstores import FAISS
from pathlib import Path
import faiss
import pickle

class DzFaiss(AbstractVectorDB,MixinTestConnection,FAISS):
    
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
    
    def test_connection(self):

        try:
            if bool(self.query_similarity_search_with_score('what is credit card?', k=1)):
                print('Connection to Faiss Vector Database succeed.')
                return True
        except ValueError as ve:
            print('Connection to Faiss Vector Database Failed.')
            print("Error raised by config file: Please check your config file", ve)
        except Exception as e:
            print('Connection to Faiss Vector Database Failed.')
            print("Unexpected error occurred:", e)
        
        return False