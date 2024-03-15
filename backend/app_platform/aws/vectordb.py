from backend.core.vectordb import AbstractVectorDB
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.vectorstores.opensearch_vector_search import OpenSearchVectorSearch
from opensearchpy import RequestsHttpConnection, AWSV4SignerAuth
from opensearchpy.exceptions import AuthorizationException

import boto3

class DzOpenSearchVectorSearch(AbstractVectorDB,MixinTestConnection,OpenSearchVectorSearch):
   
    """
    A class for interacting with the OpenSearch Vector Search service.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to the database, and OpenSearchVectorSearch for
    interfacing with the OpenSearch Vector Search service.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'VECTOR', 'OPENSEARCH_URL', 'INDEX_NAME', 'ACCESS_ID', 'REGION_NAME',
            'BULK_SIZE', 'ENGINE', and 'PLATFORM' necessary for initializing the 
            OpenSearchVectorSearch instance.
        embeddings (callable): A function for generating embeddings.

    Attributes:
        None

    Methods:
        __init__: Initializes the DzOpenSearchVectorSearch instance with the provided configuration.
        query_similarity_search_with_score: Executes a similarity search query with scores.
        test_connection: Tests the connection to the OpenSearch Vector Search service.
    """ 
    def __init__(self,config,embeddings):
        """
        Initialize the DzOpenSearchVectorSearch instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
            embeddings (callable): A function for generating embeddings.
        """
        index_name = config['VECTOR']["INDEX_NAME"]
        url = config['VECTOR']['OPENSEARCH_URL']
        bulk_size = config['VECTOR']["BULK_SIZE"]
        engine = config['VECTOR']["ENGINE"]
        aws_access_key_id = config['VECTOR']['ACCESS_ID']
        region_name = config['GENERATOR']['REGION_NAME']
        
        platform_name = config['PLATFORM']
        aws_secret_access_key = config[platform_name]['ACCESS_KEY']
               
        credentials = boto3.Session(aws_access_key_id=aws_access_key_id, 
                                    aws_secret_access_key=aws_secret_access_key).get_credentials()
        
        service = 'aoss'
        auth = AWSV4SignerAuth(credentials, region_name,service=service)


        super().__init__(opensearch_url=url,
                             index_name = index_name,
                             embedding_function = embeddings,
                             timeout = 100,
                             bulk_size=bulk_size,
                             engine = engine,
                             verify_certs = True,
                             connection_class = RequestsHttpConnection,
                             http_auth = auth)
        
    def query_similarity_search_with_score(self,query,k: int = 4):
        """
        Execute a similarity search query with scores.

        Args:
            query (str): The query for which similarity search needs to be performed.
            k (int, optional): The number of results to return. Defaults to 4.

        Returns:
            list: A list of documents with scores.
        """
        docs = self.similarity_search_with_score(query,k)
        return docs
    
    def test_connection(self):
        """
        Test the connection to the OpenSearch Vector Search service.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """

        try:
            if bool(self.query_similarity_search_with_score('what is credit card?', k=1)):
                print('Connection to Opensearch Vector Database succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to Opensearch Vector Database Failed.')
            print("Error raised by config file: Please check your config file", ve)
        except AuthorizationException as ae:
            print('Connection to Opensearch Vector Database Failed.')
            print("Authorization error: The request is forbidden. Please check your credentials.",ae)
        except Exception as e:
            print('Connection to Opensearch Vector Database Failed.')
            print("Unexpected error occurred:", e)
        
        return False
    

    

