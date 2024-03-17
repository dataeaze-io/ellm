"""A class for interacting with the OpenSearch Vector Search service."""
from __future__ import annotations

import logging

import boto3
from backend.core.mixin_text_connection import MixinTestConnection
from backend.core.vectordb import AbstractVectorDB
from langchain_community.vectorstores.opensearch_vector_search import (
    OpenSearchVectorSearch,
)
from opensearchpy import AWSV4SignerAuth, RequestsHttpConnection

logging.basicConfig(level=logging.INFO)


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
        """Initialize the DzOpenSearchVectorSearch instance.

        Args:
        ----
            config (dict): A dictionary containing configuration parameters.
            embeddings (callable): A function for generating embeddings.

        """
        index_name = config["VECTOR"]["INDEX_NAME"]
        url = config["VECTOR"]["OPENSEARCH_URL"]
        bulk_size = config["VECTOR"]["BULK_SIZE"]
        engine = config["VECTOR"]["ENGINE"]
        region_name = config["GENERATOR"]["REGION_NAME"]
        platform_name = config["PLATFORM"]
        aws_access_key_id = config[platform_name]["ACCESS_ID"]
        aws_secret_access_key = config[platform_name]["ACCESS_KEY"]
        credentials = boto3.Session(aws_access_key_id=aws_access_key_id,
                                     aws_secret_access_key=aws_secret_access_key).get_credentials()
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



