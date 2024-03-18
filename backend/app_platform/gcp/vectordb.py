"""A class for interacting with the Google Cloud Matching Engine."""
from __future__ import annotations

from backend.core.mixin_text_connection import MixinTestConnection
from backend.core.vectordb import AbstractVectorDB
from google.cloud import storage
from google.cloud.aiplatform import MatchingEngineIndex, MatchingEngineIndexEndpoint
from google.oauth2 import service_account
from langchain_community.vectorstores import MatchingEngine


class DzMatchingEngine(AbstractVectorDB,MixinTestConnection,MatchingEngine):
    """A class for interacting with the Google Cloud Matching Engine.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to the database, and MatchingEngine
    for interfacing with the Google Cloud Matching Engine.

    Attributes
    ----------
    None

    Methods
    -------
    __init__: Initializes the DzMatchingEngine instance with the provided configuration.
    query_similarity_search_with_score: Executes a similarity search query with scores.
    test_connection: Tests the connection to the Google Cloud Matching Engine.

    """

    def __init__(self: DzMatchingEngine,config: dict,embedding: callable) -> None:
        """Initialize the DzMatchingEngine instance.

        Args:
        ----
        config (dict): A dictionary containing configuration parameters.
        embedding (callable): The embedding to use for similarity search.

        """
        credentials_json = config["GCP"]["GCP_CREDENTIALS"]
        credentials = service_account.Credentials.from_service_account_file(\
            credentials_json)

        storage_client = storage.Client.from_service_account_json(credentials_json)

        project_id = config["VECTOR"]["PROJECT_ID"]
        index_id = config["VECTOR"]["INDEX_ID"]
        endpoint_id = config["VECTOR"]["ENDPOINT_ID"]
        region = config["VECTOR"]["REGION"]

        gcs_bucket_name=""


        matching_index = MatchingEngineIndex(index_name=index_id,
                                                project=project_id,
                                                location=region,
                                                credentials=credentials)

        matching_endpoint = MatchingEngineIndexEndpoint(\
            index_endpoint_name=endpoint_id,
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

    def query_similarity_search_with_score(self:DzMatchingEngine,\
        query:str,k:int=4) -> list:
        """Execute a similarity search query with scores.

        Args:
        ----
        query (str): The query for which similarity search needs to be performed.
        k (int): The number of results to return.

        Returns:
        -------
        list: The result of the similarity search query.

        """
        return self.similarity_search_with_score(query,k=k)

    def test_connection(self: DzMatchingEngine) -> bool:
        """Test the connection to the Google Cloud Matching Engine.

        Returns
        -------
        bool: True if connection succeeded, False otherwise.

        """
        return bool(self.query_similarity_search_with_score("what\
            is credit card?", k=1))
