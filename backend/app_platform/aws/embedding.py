from backend.core.embedding import AbstractEmbeddings
from langchain_community.embeddings import BedrockEmbeddings
import boto3
from langchain_community.embeddings import HuggingFaceEmbeddings


class DzBedrockEmbeddings(AbstractEmbeddings,HuggingFaceEmbeddings):
    
    def __init__(self,config):
        EMB_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
        super().__init__(model_name = EMB_MODEL_NAME)

    def get_embeddings(self,query):
        return self.embed_query(query)

# class DzBedrockEmbeddings(AbstractEmbeddings,BedrockEmbeddings):
    
#     def __init__(self,config):
#         platform_name = config['PLATFORM']
        
#         aws_secret_access_key = config[platform_name]['ACCESS_KEY']

#         aws_access_key_id = config['EMBEDDING']['ACCESS_ID']
#         region_name = config['EMBEDDING']['REGION_NAME']
        
#         model_id = config['EMBEDDING']['MODEL_ID']

#         # Create a boto3 client for a specific AWS service
#         BEDROCK_CLIENT = boto3.client(
#             service_name='bedrock-runtime',
#             aws_access_key_id=aws_access_key_id,
#             aws_secret_access_key=aws_secret_access_key,
#             region_name=region_name
#         )
#         super().__init__(model_id=model_id,client=BEDROCK_CLIENT)

#     def get_embeddings(self,query):
#         return self.embed_query(query)
        
    
