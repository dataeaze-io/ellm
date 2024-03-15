from backend.core.vectordb import AbstractVectorDB
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.vectorstores import MatchingEngine
from google.cloud.aiplatform import MatchingEngineIndex, MatchingEngineIndexEndpoint
from google.oauth2 import service_account
from google.cloud import storage

class DzMatchingEngine(AbstractVectorDB,MixinTestConnection,MatchingEngine):
    def __init__(self,config,embedding):
        
        
        credentials_json = config['GCP']['GCP_CREDENTIALS']
        credentials = service_account.Credentials.from_service_account_file(credentials_json)
        
        storage_client = storage.Client.from_service_account_json(credentials_json)
        
        project_id = config['VECTOR']['PROJECT_ID']
        index_id = config['VECTOR']['INDEX_ID']
        endpoint_id = config['VECTOR']['ENDPOINT_ID']
        region = config['VECTOR']['REGION']
        
        gcs_bucket_name=''

        
        matching_index = MatchingEngineIndex(index_name=index_id,
                                                project=project_id,
                                                location=region,
                                                credentials=credentials)
        
        matching_endpoint = MatchingEngineIndexEndpoint(index_endpoint_name=endpoint_id,
                                                            project=project_id,
                                                            location=region,
                                                            credentials=credentials)
        

        super().__init__(project_id=project_id,
                         index=matching_index,
                         endpoint=matching_endpoint,
                         embedding=embedding,
                         gcs_client=storage_client,
                         gcs_bucket_name=gcs_bucket_name,
                         credentials=credentials)
    
    def query_similarity_search_with_score(self,query,k):
        docs = self.similarity_search_with_score(query,k=4)
        return docs
    
    def test_connection(self):

        try:
            if bool(self.query_similarity_search_with_score('what is credit card?', k=1)):
                print('Connection to GCP VectorSearch Database succeed.')
                return True
        except ValueError as ve:
            print('Connection to GCP VectorSearch Database Failed.')
            print("Error raised by config file: Please check your config file", ve)
        except Exception as e:
            print('Connection to GCP VectorSearch Database Failed.')
            print("Unexpected error occurred:", e)
        
        return False
    