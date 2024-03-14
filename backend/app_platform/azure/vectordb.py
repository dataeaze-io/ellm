from backend.core.vectordb import AbstractVectorDB
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.vectorstores.azuresearch import AzureSearch

class DzAzureSearch(AbstractVectorDB,MixinTestConnection,AzureSearch):
    def __init__(self,config,embedding):
        
        platform_name  = config['PLATFORM']
        
        index_name = config['VECTOR']['INDEX_NAME']
        azure_search_endpoint = config['VECTOR']['AZURE_SEARCH_ENDPOINT']
        azure_search_key = config[platform_name]['AZURE_SEARCH_KEY']

        super().__init__(azure_search_endpoint=azure_search_endpoint,
                         azure_search_key=azure_search_key,
                         index_name=index_name,
                         embedding_function=embedding.embed_query,
                         semantic_configuration_name="default")
    
    def query_similarity_search_with_score(self,query,k):
        docs = self.vector_search_with_score(query=query,k=k)
        return docs
    
    def test_connection(self):

        try:
            if bool(self.query_similarity_search_with_score('what is credit card?', k=1)):
                print('Connection to AzureSearch Vector Database succeed.')
                return True
        except ValueError as ve:
            print('Connection to AzureSearch Vector Database Failed.')
            print("Error raised by config file: Please check your config file", ve)
        except Exception as e:
            print('Connection to AzureSearch Vector Database Failed.')
            print("Unexpected error occurred:", e)
        
        return False
    