"""A class for interacting with the OpenSearch Vector Search service."""
from __future__ import annotations

import boto3
from backend.core.mixin_text_connection import MixinTestConnection
from backend.core.vectordb import AbstractVectorDB
from langchain_community.vectorstores.opensearch_vector_search import (
    OpenSearchVectorSearch,
)
from opensearchpy import AWSV4SignerAuth, RequestsHttpConnection


class DzOpenSearchVectorSearch(AbstractVectorDB, MixinTestConnection, \
    OpenSearchVectorSearch):
    """A class for interacting with the OpenSearch Vector Search service.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to the database,
    and OpenSearchVectorSearch for
    interfacing with the OpenSearch Vector Search service.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'VECTOR', 'OPENSEARCH_URL', 'INDEX_NAME', 'ACCESS_ID', 'REGION_NAME',
            'BULK_SIZE', 'ENGINE', and 'PLATFORM' necessary for initializing the
            OpenSearchVectorSearch instance.
        embeddings (callable): A function for generating embeddings.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzOpenSearchVectorSearch \
            instance with the provided configuration.
        query_similarity_search_with_score: \
            Executes a similarity search query with scores.
        test_connection: Tests the connection to the OpenSearch Vector Search service.

    """

    def __init__(self:DzOpenSearchVectorSearch, \
        config: dict, embeddings: callable) -> None:

        index_name:str = str(config["VECTOR"]["INDEX_NAME"])
        url:str = str(config["VECTOR"]["OPENSEARCH_URL"])
        bulk_size:int = int(config["VECTOR"]["BULK_SIZE"])
        engine:str = str(config["VECTOR"]["ENGINE"])
        region_name:str = str(config["GENERATOR"]["REGION_NAME"])
        platform_name:str = str(config["PLATFORM"])
        __aws_access_key_id:str = str(config[platform_name]["ACCESS_ID"])
        __aws_secret_access_key:str = str(config[platform_name]["ACCESS_KEY"])
        credentials = boto3.Session(aws_access_key_id=__aws_access_key_id,
                                     aws_secret_access_key=__aws_secret_access_key).get_credentials()
        service = "aoss"
        auth = AWSV4SignerAuth(credentials, region_name, service=service)
        super().__init__(opensearch_url=url,
                         index_name=index_name,
                         embedding_function=embeddings,
                         timeout=100,
                         bulk_size=bulk_size,
                         engine=engine,
                         verify_certs=True,
                         connection_class=RequestsHttpConnection,
                         http_auth=auth)

    def query_similarity_search_with_score(self:DzOpenSearchVectorSearch, \
        query: str, k: int = 4) -> list:
        """Execute a similarity search query with scores.

        Args:
        ----
            query (str): The query for which similarity search needs to be performed.
            k (int, optional): The number of results to return. Defaults to 4.

        Returns:
        -------
            list: A list of documents with scores.

        """
        return self.similarity_search_with_score(query, k)

    def test_connection(self:DzOpenSearchVectorSearch) -> bool:
        """Test the connection to the OpenSearch Vector Search service.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.query_similarity_search_with_score\
                ("what is credit card?", k=1))
        
    def update_vectordb(self,texts:list,metadata:list,embedding_model:callable,embeddings:list=None)-> None:
        """Update texts and metadata to the OpenSearch Vector Search Database.

        Returns
        -------
            None.

        """
        
        if embeddings is not None: 
            self.from_embeddings(
                texts = texts,
                metadatas=metadata,
                embedding=embedding_model,
                embeddings=embeddings,
                timeout=10000)
        
        else:
            self.from_texts(
                texts=texts,
                metadatas=metadata,
                embedding=embedding_model,
                timeout=10000
            )
            




