from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.chat_models import ChatOpenAI

class DzChatOpenAI(AbstractGenrator,MixinTestConnection,ChatOpenAI):
    """
    A class for interacting with the OpenAI Chat model.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and ChatOpenAI for 
    interfacing with the OpenAI Chat model.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'OPENAI_API_KEY', 'GENERATOR', 'MODEL_NAME', 'TEMPERATURE',
            and 'MAX_TOKENS' necessary for initializing the ChatOpenAI instance.

    Attributes:
        None

    Methods:
        __init__: Initializes the DzChatOpenAI instance with the provided configuration.
        generate_response: Generates a response for the input text using the OpenAI Chat model.
        test_connection: Tests the connection to the OpenAI Chat model.
    """
    def __init__(self,config) -> None:
        """
        Initialize the DzChatOpenAI instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
        """
        platform_name  = config['PLATFORM']
        
        OPENAI_API_KEY= config[platform_name]['OPENAI_API_KEY']
        MODEL_NAME = config['GENERATOR']['MODEL_NAME']
        TEMPERATURE = config['GENERATOR']['TEMPERATURE']
        MAX_TOKENS = config['GENERATOR']['MAX_TOKENS']
        super().__init__(openai_api_key=OPENAI_API_KEY,
                         model_name=MODEL_NAME,
                         temperature=TEMPERATURE,
                         max_tokens=MAX_TOKENS)

    def generate_response(self, input_text):
        """
        Generate a response for the input text using the OpenAI Chat model.

        Args:
            input_text (str): The input text for which response needs to be generated.

        Returns:
            str: The generated response from the OpenAI Chat model.
        """
        response = self.predict(input_text)
        return(response)
    
    def test_connection(self):
        """
        Test the connection to the OpenAI Chat model.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """
        try:
            if bool(self.invoke('What is openai?')):
                print('Connection to On_premise generator succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to On_premise generator failed.')
            print("Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    
    

