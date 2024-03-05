from backend.core.vectordb import AbstractVectorDB
from langchain_community.vectorstores.azuresearch import AzureSearch

class DzAzureSearch(AbstractVectorDB,AzureSearch):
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
    