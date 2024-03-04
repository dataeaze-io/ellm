from backend.core.vectordb import AbstractVectorDB
from langchain_community.vectorstores.opensearch_vector_search import OpenSearchVectorSearch
from opensearchpy import RequestsHttpConnection, AWSV4SignerAuth
import boto3

class DzOpenSearchVectorSearch(AbstractVectorDB,OpenSearchVectorSearch):
    
    def __init__(self,config,embeddings):
        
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
        docs = self.similarity_search_with_score(query,k)
        return docs
    
# from backend.app_platform.aws.embedding import DzBedrockEmbeddings

# from dynaconf import Dynaconf
# config_file = '/home/user/Dataeaze/DataSci/Enterprise_llm/bankereaze/backend/config/aws_config.toml'
# secret_config_file = '/home/user/Dataeaze/DataSci/Enterprise_llm/.secrets.toml'
# cfg = Dynaconf(settings_files=[config_file,secret_config_file])

# embeddings = DzBedrockEmbeddings(config=cfg)    
    
# query = 'What are the safeguards that banks should take for preventing misuse of lost/stolen cards?'
# test = DzOpenSearchVectorSearch(config=cfg,embeddings=embeddings)
# print(test.query_similarity_search_with_score(query))
    

