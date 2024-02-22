from abc import ABC, abstractmethod
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.embeddings import AzureOpenAIEmbeddings
from sentence_transformers import SentenceTransformer
import importlib

# import backend.config as cfg

class AbstractEmbeddings(ABC):
     
    @abstractmethod
    def get_embeddings(self):
        pass


class DZHuggingFaceEmbeddings(AbstractEmbeddings,HuggingFaceEmbeddings):
    
    def __init__(self,config):
        super().__init__(model_name = config.EMB_MODEL_NAME)

    def get_embeddings(self,query):
        return self.embed_query(query)
             
    
class DZAzureEmbeddings(AbstractEmbeddings,AzureOpenAIEmbeddings):
    
    def __init__(self, config):
                
        azure_openai_endpoint = 'https://enterprisellm.openai.azure.com/'
        azure_openai_key = 'f23a7691b04041cd9ef03e9b652606a0'
        aure_model_deployment_name = 'llmembeddingmodel'
        azure_openai_api_version = "2023-05-15"
        
        super().__init__(
                azure_endpoint = azure_openai_endpoint,
                api_key = azure_openai_key,
                azure_deployment=aure_model_deployment_name,      
                openai_api_version=azure_openai_api_version)
    
    def get_embeddings(self,query):
        return self.embed_query(query)
    
    

class DZEmbeddingModel():
    def __init__(self, config):
        self.embedding_name = 'DZ' + str(config.EMBEDDER)
        self.service = getattr(importlib.import_module(__name__), self.embedding_name)
        self._embedding_model = self.service(config)
            
    def get_embedding(self):
        return self._embedding_model.get_embedding()
        

