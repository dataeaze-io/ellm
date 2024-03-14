from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.embeddings import BedrockEmbeddings
import boto3

class DzBedrockEmbeddings(AbstractEmbeddings,MixinTestConnection,BedrockEmbeddings):
    
    def __init__(self,config):
        platform_name:str = config['PLATFORM']
        
        aws_secret_access_key:str = config[platform_name]['ACCESS_KEY']

        aws_access_key_id:str = config['EMBEDDING']['ACCESS_ID']
        region_name:str = config['EMBEDDING']['REGION_NAME']
        
        model_id:str = config['EMBEDDING']['MODEL_ID']

        # Create a boto3 client for a specific AWS service
        BEDROCK_CLIENT = boto3.client(
            service_name='bedrock-runtime',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
        super().__init__(model_id=model_id,client=BEDROCK_CLIENT)

    def get_embeddings(self,query):
        return self.embed_query(query)


    def test_connection(self):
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
    
        
    
