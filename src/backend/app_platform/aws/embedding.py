"""A class for with the Bedrock Embeddings model for generating embeddings."""

from __future__ import annotations

import logging

import boto3
from langchain_community.embeddings import BedrockEmbeddings

from src.backend.core.embedding import AbstractEmbeddings
from src.backend.core.handler import handle_gracefully
from src.backend.core.mixin_text_connection import MixinTestConnection

logging.basicConfig(level=logging.INFO)

class DzBedrockEmbeddings(AbstractEmbeddings,MixinTestConnection,\
    BedrockEmbeddings):
    """A class for with the Bedrock Embeddings model for generating embeddings.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    MixinTestConnection for testing connection to the model, and BedrockEmbeddings for
    interfacing with the Bedrock Embeddings model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'EMBEDDING', 'ACCESS_KEY', 'ACCESS_ID', 'REGION_NAME',
            and 'MODEL_ID' necessary for initializing the BedrockEmbeddings instance.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzBedrockEmbeddings \
            instance with the provided configuration.
        get_embeddings: Retrieves embeddings for a given \
            query from the Bedrock Embeddings model.
        test_connection: Tests the connection to the Bedrock Embeddings model.

    """

    def __init__(self:DzBedrockEmbeddings,config: dict) -> None:

        try:

            platform_name:str = str(config["PLATFORM"])

            __aws_secret_access_key:str = str(config[platform_name]["ACCESS_KEY"])

            __aws_access_key_id:str = str(config[platform_name]["ACCESS_ID"])
            region_name:str = str(config["EMBEDDING"]["REGION_NAME"])

            model_id:str = str(config["EMBEDDING"]["MODEL_ID"])

            # Create a boto3 client for the Bedrock Runtime service
            bedrock_client = boto3.client(
                service_name="bedrock-runtime",
                aws_access_key_id=__aws_access_key_id,
                aws_secret_access_key=__aws_secret_access_key,
                region_name=region_name,
            )
            super().__init__(model_id=model_id,client=bedrock_client)
        except Exception as e:
            logging.exception("Exception in DzBedrockEmbeddings:")
            handle_gracefully(e)

    def get_embeddings(self:DzBedrockEmbeddings,query:str) -> str:
        """Retrieve embeddings for a given query from the Bedrock Embeddings model.

        Args:
        ----
            query (str): The query for which embeddings need to be generated.

        Returns:
        -------
            str: The embeddings generated for the given query.

        """
        try:
            return self.embed_query(query)
        except Exception as e:
            logging.exception("Exception in get_embeddings of DzBedrockEmbeddings:")
            handle_gracefully(e)
            return False


    def test_connection(self:DzBedrockEmbeddings) -> bool:
        """Test the connection to the Bedrock Embeddings model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        try:
            return bool(self.get_embeddings("what"))
        except Exception as e:
                logging.exception\
                    ("Exception in test_connection of DzBedrockEmbeddings:")
                handle_gracefully(e)
                return False





