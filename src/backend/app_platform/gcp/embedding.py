"""A class for obtaining embeddings using Google Generative AI."""
from __future__ import annotations

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.backend.core.embedding import AbstractEmbeddings
from src.backend.core.mixin_text_connection import MixinTestConnection


class DzGoogleGenerativeAIEmbeddings(AbstractEmbeddings,MixinTestConnection,\
    GoogleGenerativeAIEmbeddings):
    """A class for obtaining embeddings using Google Generative AI.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    MixinTestConnection for testing connection to the embedding service,
    and GoogleGenerativeAIEmbeddings for interfacing with Google Generative AI.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'EMBEDDING', 'API_KEY', 'MODEL_NAME' necessary for \
                initializing the DzGoogleGenerativeAIEmbeddings instance.

    Attributes:
    ----------
        None

    Methods:
    -------
    __init__: Initializes the DzGoogleGenerativeAIEmbeddings \
        instance with the provided configuration.
    get_embeddings: Retrieves embeddings for the given query.
    test_connection: Tests the connection to the \
        Google Generative AI Embeddings service.

    """

    def __init__(self: DzGoogleGenerativeAIEmbeddings,config: dict) -> None:

        platform = config["PLATFORM"]
        api_key = config[platform]["API_KEY"]
        model=config["EMBEDDING"]["MODEL_NAME"]
        super().__init__(google_api_key=api_key,model=model)


    def get_embeddings(self: DzGoogleGenerativeAIEmbeddings,query: str) -> str:
        """Retrieve embeddings for the given query.

        Args:
        ----
            query (str): The text query for which embeddings are to be obtained.

        Returns:
        -------
            str: The embeddings for the given query.

        """
        return self.embed_query(query)

    def test_connection(self: DzGoogleGenerativeAIEmbeddings) -> bool:
        """Test the connection to the Google Generative AI Embeddings service.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.get_embeddings("what"))

