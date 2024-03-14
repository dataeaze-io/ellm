from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain.embeddings import AzureOpenAIEmbeddings
                
class DzAzureOpenAIEmbeddings(AbstractEmbeddings,MixinTestConnection,AzureOpenAIEmbeddings):
    
    def __init__(self, config):
        
        platform_name  = config['PLATFORM']
               
        azure_endpoint = config['EMBEDDING']['AZURE_ENDPOINT']
        azure_key = config[platform_name]['AZURE_KEY']
        azure_deployment=config['EMBEDDING']['AZURE_DEPLOYMENT']
        openai_api_version=config['EMBEDDING']['OPENAI_API_VERSION']
        

        super().__init__(azure_endpoint = azure_endpoint,
                         api_key=azure_key,
                         azure_deployment = azure_deployment, 
                         openai_api_version=openai_api_version)
    
    def get_embeddings(self,query):
        return self.embed_query(query)
    
    def test_connection(self):
        try:
            if bool(self.get_embeddings('what')):
                print('Connection to Azure Embedding succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to Azure Embedding failed.')
            print("Error raised by Azure service: Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    