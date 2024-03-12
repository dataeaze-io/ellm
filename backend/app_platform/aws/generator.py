from backend.core.generator import AbstractGenrator
from langchain_community.chat_models import BedrockChat
from backend.core.mixin_text_connection import MixinTestConnection
import boto3


class DzBedrockChat(AbstractGenrator,MixinTestConnection,BedrockChat):
    def __init__(self,config) -> None:
        
        platform_name = config['PLATFORM']
        aws_secret_access_key = config[platform_name]['ACCESS_KEY']

        aws_access_key_id = config['GENERATOR']['ACCESS_ID']
        region_name = config['GENERATOR']['REGION_NAME']
        
        model_id = config['GENERATOR']['MODEL_ID']
        temperature = config['GENERATOR']['TEMPERATURE']
        max_tokens = config['GENERATOR']['MAX_TOKENS']

        # Create a boto3 client for a specific AWS service
        BEDROCK_CLIENT = boto3.client(
            service_name='bedrock-runtime',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
        model_kwargs = {"temperature":temperature,'max_tokens_to_sample':max_tokens}
        super().__init__(model_id=model_id,client=BEDROCK_CLIENT,model_kwargs=model_kwargs)

    def generate_response(self, input_text):
        response = self.predict(input_text)
        return(response)
    
    def test_connection(self):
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
    
