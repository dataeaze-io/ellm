from backend.core.vectordb import AbstractVectorDB
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.vectorstores.azuresearch import AzureSearch

class DzAzureSearch(AbstractVectorDB,MixinTestConnection,AzureSearch):
    """
    A class for interacting with the Azure Search Vector Database.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to the database, and AzureSearch for 
    interfacing with the Azure Search Vector Database.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'VECTOR', 'INDEX_NAME', 'AZURE_SEARCH_ENDPOINT', and 'AZURE_SEARCH_KEY'
            necessary for initializing the AzureSearch instance.
        embedding (callable): A function for generating embeddings.

    Attributes:
        None

    Methods:
        __init__: Initializes the DzAzureSearch instance with the provided configuration.
        query_similarity_search_with_score: Executes a similarity search query with scores.
        test_connection: Tests the connection to the Azure Search Vector Database.
    """
    def __init__(self,config,embedding):
        """
        Initialize the DzAzureSearch instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
            embedding (callable): A function for generating embeddings.
        """
        
        platform_name  = config['PLATFORM']
        
        index_name = config['VECTOR']['INDEX_NAME']
        azure_search_endpoint = config['VECTOR']['AZURE_SEARCH_ENDPOINT']
        azure_search_key = config[platform_name]['AZURE_SEARCH_KEY']

        super().__init__(azure_search_endpoint=azure_search_endpoint,
                         azure_search_key=azure_search_key,
                         index_name=index_name,
                         embedding_function=embedding,
                         semantic_configuration_name="default")
    
    def query_similarity_search_with_score(self,query,k):
        """
        Execute a similarity search query with scores.

        Args:
            query (str): The query for which similarity search needs to be performed.
            k (int): The number of results to return.

        Returns:
            list: A list of documents with scores.
        """
        
        docs = self.vector_search_with_score(query=query,k=k)
        return docs
    
    def test_connection(self):
        """
        Test the connection to the Azure Search Vector Database.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """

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
    