from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.embeddings import HuggingFaceEmbeddings

class DzHuggingFaceEmbeddings(AbstractEmbeddings,MixinTestConnection,HuggingFaceEmbeddings):
    """
    A class for interacting with the Hugging Face Embeddings model.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    MixinTestConnection for testing connection to the model, and HuggingFaceEmbeddings for 
    interfacing with the Hugging Face Embeddings model.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'EMBEDDING' and 'MODEL_NAME' necessary for initializing the HuggingFaceEmbeddings instance.

    Attributes:
        None

    Methods:
        __init__: Initializes the DzHuggingFaceEmbeddings instance with the provided configuration.
        get_embeddings: Retrieves embeddings for a given query from the Hugging Face Embeddings model.
        test_connection: Tests the connection to the Hugging Face Embeddings model.
    """
    def __init__(self,config):
        """
        Initialize the DzHuggingFaceEmbeddings instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
        """
        super().__init__(model_name = config["EMBEDDING"]["MODEL_NAME"])

    def get_embeddings(self,query):
        """
        Retrieve embeddings for a given query from the Hugging Face Embeddings model.

        Args:
            query (str): The query for which embeddings need to be generated.

        Returns:
            str: The embeddings generated for the given query.
        """
        return self.embed_query(query)
    
    def test_connection(self):
        """
        Test the connection to the Hugging Face Embeddings model.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """
        try:
            if bool(self.get_embeddings('what')):
                print('Connection to On_premise Embedding succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to On_premise Embedding failed.')
            print("Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    
    