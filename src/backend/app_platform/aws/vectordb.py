"""A class for interacting with the OpenSearch Vector Search service."""
from __future__ import annotations

import logging

import boto3
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_community.vectorstores.opensearch_vector_search import (
    OpenSearchVectorSearch,
)
from opensearchpy import AWSV4SignerAuth, RequestsHttpConnection

from src.backend.core.handler import handle_gracefully
from src.backend.core.mixin_text_connection import MixinTestConnection
from src.backend.core.vectordb import AbstractVectorDB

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
        config: dict, embeddings: callable, index_name:str | None=None) -> None:

        try:
            if config["VECTOR"]["LOCALHOST"] == "False":

                index_name:str = str(config["VECTOR"]["INDEX_NAME"])
                url:str = str(config["VECTOR"]["OPENSEARCH_URL"])
                bulk_size:int = int(config["VECTOR"]["BULK_SIZE"])
                engine:str = str(config["VECTOR"]["ENGINE"])
                region_name:str = str(config["VECTOR"]["REGION_NAME"])
                platform_name:str = str(config["PLATFORM"])
                __aws_access_key_id:str = str(config[platform_name]["ACCESS_ID"])
                __aws_secret_access_key:str = str(config[platform_name]["ACCESS_KEY"])
                credentials = boto3.Session(aws_access_key_id=__aws_access_key_id,
                                            aws_secret_access_key=__aws_secret_access_key).get_credentials()
                if str(config["VECTOR"]["SERVERLESS"]) == "False":
                    service = "es"
                else:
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
            else:
                if index_name is None:
                    index_name = config["VECTOR"]["INDEX_NAME"]
                else:
                    index_name = index_name
                super().__init__(opensearch_url=config["VECTOR"]["OPENSEARCH_URL"],
                                index_name=index_name,
                                embedding_function=embeddings,
                                connection_class = RequestsHttpConnection,
                                verify_certs = False)


        except Exception as e:
            logging.exception("Exception in DzBedrockChat:")
            handle_gracefully(e)


    def query_from_documents(self:DzOpenSearchVectorSearch, \
        pdf_path:str, embedding_model:callable)-> any:
        """Query documents from a PDF file.

        Args:
        ----
        self (DzOpenSearchVectorSearch): Instance of the DzOpenSearchVectorSearch class.
        pdf_path (str): Path to the PDF file.
        embedding_model (YourEmbeddingModelType): The embedding model to use.

        Returns:
        -------
        Union[YourResultType, bool]: Query result if successful, False otherwise.

        """
        try:
            loader = PyMuPDFLoader(pdf_path)
            text_splitter = RecursiveCharacterTextSplitter\
                .from_tiktoken_encoder(chunk_size = 500, chunk_overlap = 50)
            documents = loader.load()
            chunks = text_splitter.split_documents(documents)
            return self.from_documents(chunks, embedding_model,\
                index_name="circular-index",opensearch_url=\
                    "https://arkia4mxzswne2x9tbj5.us-west-2.aoss.amazonaws.com")
        except Exception as e:
            logging.exception("Exception in query_from_documents of DzBedrockChat:")
            handle_gracefully(e)
            return False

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
        try:
            return self.similarity_search_with_score(query, k)
        except Exception as e:
            logging.exception\
                ("Exception in query_similarity_search_with_score of DzBedrockChat:")
            handle_gracefully(e)
            return False

    def test_connection(self:DzOpenSearchVectorSearch) -> bool:
        """Test the connection to the OpenSearch Vector Search service.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        try:
            return bool(self.query_similarity_search_with_score\
                ("what is credit card?", k=1))
        except Exception as e:
            logging.exception("Exception in test_connection of DzBedrockChat:")
            handle_gracefully(e)
            return False

    def update_vectordb(self:DzOpenSearchVectorSearch,\
        texts:list,metadata:list,bulk_size:int=200000)-> None:
        """Update texts and metadata to the OpenSearch Vector Search Database.

        Returns
        -------
            None.

        """
        try:
            self.add_texts(
                texts=texts,
                metadatas=metadata,
                bulk_size=bulk_size,
            )
        except Exception as e:
            logging.exception("Exception in update_vectordb of DzBedrockChat:")
            handle_gracefully(e)
            return False
    
    def get_sub_dataset(self:DzOpenSearchVectorSearch,doc_ids:list,regulator_name)->list:
        
        """Create the subset of dataset for given ids."""
        
        query = {
            "query": {
                "ids": {
                    "values": doc_ids
                }
            },
            "size": len(doc_ids)
        }
        index_name = regulator_name + "_index"
        
        vectordb_results = self.client.search(index=index_name,body=query)
        
        # print(vectordb_results['hits'],flush=True)
        subset_embeddings = [vectordb_results['hits']['hits'][i]['_source']['vector_field'] for i in range(len(vectordb_results))]
        subset_text = [vectordb_results['hits']['hits'][i]['_source']['text'] for i in range(len(vectordb_results))]
        subset_metadata = [vectordb_results['hits']['hits'][i]['_source']['metadata'] for i in range(len(vectordb_results))]
        
        return subset_embeddings,subset_text,subset_metadata



