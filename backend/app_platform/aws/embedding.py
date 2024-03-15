from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.embeddings import BedrockEmbeddings
import boto3

class DzBedrockEmbeddings(AbstractEmbeddings,MixinTestConnection,BedrockEmbeddings):
    """
    A class for interacting with the Bedrock Embeddings model for generating embeddings.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    MixinTestConnection for testing connection to the model, and BedrockEmbeddings for 
    interfacing with the Bedrock Embeddings model.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'EMBEDDING', 'ACCESS_KEY', 'ACCESS_ID', 'REGION_NAME',
            and 'MODEL_ID' necessary for initializing the BedrockEmbeddings instance.

    Attributes:
        BEDROCK_CLIENT (boto3.client): A boto3 client for the Bedrock Runtime service
            used for interacting with the model.

    Methods:
        __init__: Initializes the DzBedrockEmbeddings instance with the provided configuration.
        get_embeddings: Retrieves embeddings for a given query from the Bedrock Embeddings model.
        test_connection: Tests the connection to the Bedrock Embeddings model.
    """
    
    def __init__(self,config):
        """
        Initialize the DzBedrockEmbeddings instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
        """   
        platform_name:str = config['PLATFORM']
        
        aws_secret_access_key:str = config[platform_name]['ACCESS_KEY']

        aws_access_key_id:str = config['EMBEDDING']['ACCESS_ID']
        region_name:str = config['EMBEDDING']['REGION_NAME']
        
        model_id:str = config['EMBEDDING']['MODEL_ID']

        # Create a boto3 client for the Bedrock Runtime service
        BEDROCK_CLIENT = boto3.client(
            service_name='bedrock-runtime',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
        super().__init__(model_id=model_id,client=BEDROCK_CLIENT)

    def get_embeddings(self,query):
        """
        Retrieve embeddings for a given query from the Bedrock Embeddings model.

        Args:
            query (str): The query for which embeddings need to be generated.

        Returns:
            str: The embeddings generated for the given query.
        """
        return self.embed_query(query)


    def test_connection(self):
        """
        Test the connection to the Bedrock Embeddings model.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """
        try:
            if bool(self.get_embeddings('what')):
                print('Connection to AWS bedrock Embedding succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to AWS bedrock Embedding failed.')
            print("Error raised by bedrock service: Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    
        
    
