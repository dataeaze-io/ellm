from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_google_genai import GoogleGenerativeAIEmbeddings
                
class DzGoogleGenerativeAIEmbeddings(AbstractEmbeddings,MixinTestConnection,GoogleGenerativeAIEmbeddings):
    
    def __init__(self,config):
        
        platform = config['PLATFORM']
        api_key = config[platform]['API_KEY']
        model=config['EMBEDDING']['MODEL']
        super().__init__(google_api_key=api_key,model=model)
 
    
    def get_embeddings(self,query):
        return self.embed_query(query)
    
    def test_connection(self):
        try:
            if bool(self.get_embeddings('what')):
                print('Connection to GCP Embedding succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to GCP Embedding failed.')
            print("Error raised by GCP service: Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    