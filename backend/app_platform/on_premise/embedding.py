from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.embeddings import HuggingFaceEmbeddings

class DzHuggingFaceEmbeddings(AbstractEmbeddings,MixinTestConnection,HuggingFaceEmbeddings):
    
    def __init__(self,config):
        super().__init__(model_name = config["EMBEDDING"]["MODEL_NAME"])

    def get_embeddings(self,query):
        return self.embed_query(query)
    
    def test_connection(self):
        try:
            if bool(self.get_embeddings('what')):
                print('Connection to On_premise Embedding succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to On_premise Embedding failed.')
            print("Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    
    