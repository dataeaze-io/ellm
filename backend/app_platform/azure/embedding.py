from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain.embeddings import AzureOpenAIEmbeddings
                
class DzAzureOpenAIEmbeddings(AbstractEmbeddings,MixinTestConnection,AzureOpenAIEmbeddings):
    """
    A class for interacting with the Azure OpenAI Embeddings service.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    MixinTestConnection for testing connection to the service, and AzureOpenAIEmbeddings for 
    interfacing with the Azure OpenAI Embeddings service.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'EMBEDDING', 'AZURE_ENDPOINT', 'AZURE_KEY', 'AZURE_DEPLOYMENT',
            and 'OPENAI_API_VERSION' necessary for initializing the AzureOpenAIEmbeddings instance.

    Attributes:
        None

    Methods:
        __init__: Initializes the DzAzureOpenAIEmbeddings instance with the provided configuration.
        get_embeddings: Retrieves embeddings for a given query from the Azure OpenAI Embeddings service.
        test_connection: Tests the connection to the Azure OpenAI Embeddings service.
    """
    def __init__(self, config):
        """
        Initialize the DzAzureOpenAIEmbeddings instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
        """
        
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
        """
        Retrieve embeddings for a given query from the Azure OpenAI Embeddings service.

        Args:
            query (str): The query for which embeddings need to be generated.

        Returns:
            str: The embeddings generated for the given query.
        """
        return self.embed_query(query)
    
    def test_connection(self):
        """
        Test the connection to the Azure OpenAI Embeddings service.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """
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
    