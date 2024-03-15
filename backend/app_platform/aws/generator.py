from backend.core.generator import AbstractGenrator
from langchain_community.chat_models import BedrockChat
from backend.core.mixin_text_connection import MixinTestConnection
import boto3


class DzBedrockChat(AbstractGenrator,MixinTestConnection,BedrockChat):
    """
    A class for interacting with the Bedrock Chat model for generating responses.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and BedrockChat for 
    interfacing with the Bedrock Chat model.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GENERATOR', 'ACCESS_KEY', 'ACCESS_ID', 'REGION_NAME',
            'MODEL_ID', 'TEMPERATURE', and 'MAX_TOKENS' necessary for initializing
            the BedrockChat instance.

    Attributes:
        BEDROCK_CLIENT (boto3.client): A boto3 client for the Bedrock Runtime service
            used for interacting with the model.

    Methods:
        __init__: Initializes the DzBedrockChat instance with the provided configuration.
        generate_response: Generates a response for the input text using the Bedrock Chat model.
        test_connection: Tests the connection to the Bedrock Chat model.
    """
    
    def __init__(self,config) -> None:
        
        """
        Initialize the DzBedrockChat instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
        """
        
        platform_name = config['PLATFORM']
        aws_secret_access_key = config[platform_name]['ACCESS_KEY']

        aws_access_key_id = config['GENERATOR']['ACCESS_ID']
        region_name = config['GENERATOR']['REGION_NAME']
        
        model_id = config['GENERATOR']['MODEL_ID']
        temperature = config['GENERATOR']['TEMPERATURE']
        max_tokens = config['GENERATOR']['MAX_TOKENS']

        # Create a boto3 client for the Bedrock Runtime service
        BEDROCK_CLIENT = boto3.client(
            service_name='bedrock-runtime',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )

        # For claude v3 the max token parameter name is "max_tokens" for claude v2 use "max_tokens_to_sample"
        model_kwargs = {"temperature":temperature,'max_tokens':max_tokens}
        super().__init__(model_id=model_id,client=BEDROCK_CLIENT,model_kwargs=model_kwargs)

    def generate_response(self, input_text):
        """
        Generate a response for the input text using the Bedrock Chat model.

        Args:
            input_text (str): The input text for which response needs to be generated.

        Returns:
            str: The generated response from the Bedrock Chat model.
        """
        response = self.predict(input_text)
        return(response)
    
    def test_connection(self):
        """
        Test the connection to the Bedrock Chat model.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """
        try:
            if bool(self.invoke('What is aws?')):
                print('Connection to AWS bedrock generator succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to AWS bedrock generator failed.')
            print("Error raised by bedrock service: Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    
