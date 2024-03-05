from backend.core.embedding import AbstractEmbeddings
from langchain.embeddings import AzureOpenAIEmbeddings
                
class DzAzureOpenAIEmbeddings(AbstractEmbeddings,AzureOpenAIEmbeddings):
    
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