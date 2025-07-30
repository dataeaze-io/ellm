"""A class for interacting with the Hugging Face Embeddings model."""

from __future__ import annotations

from langchain_community.embeddings import HuggingFaceEmbeddings
"""A class for interacting with the Hugging Face Embeddings model."""

from __future__ import annotations

from langchain_community.embeddings import HuggingFaceEmbeddings

from src.backend.core.embedding import AbstractEmbeddings
from src.backend.core.mixin_text_connection import MixinTestConnection
# from langchain_huggingface import HuggingFaceEmbeddings
# from langchain_openai import OpenAIEmbeddings
from langchain.embeddings.infinity import InfinityEmbeddings


class DzBertEmbeddings(AbstractEmbeddings,MixinTestConnection,InfinityEmbeddings):
    """A class for generating text embeddings using a BERT-based model.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    MixinTestConnection for testing connection to the model, \
        and HuggingFaceEmbeddings for
    interfacing with the Hugging Face Embeddings model.
    MixinTestConnection for testing connection to the model, \
        and HuggingFaceEmbeddings for
    interfacing with the Hugging Face Embeddings model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'EMBEDDING' and 'MODEL_NAME' necessary for initializing \
                the HuggingFaceEmbeddings instance.
            'EMBEDDING' and 'MODEL_NAME' necessary for initializing \
                the HuggingFaceEmbeddings instance.

    Attributes:
    ----------
        None
        None

    Methods:
    -------
        __init__: Initializes the DzHuggingFaceEmbeddings instance\
            with the provided configuration.
        get_embeddings: Retrieves embeddings for a given query from \
            the Hugging Face Embeddings model.
        test_connection: Tests the connection to the Hugging Face Embeddings model.

        __init__: Initializes the DzHuggingFaceEmbeddings instance\
            with the provided configuration.
        get_embeddings: Retrieves embeddings for a given query from \
            the Hugging Face Embeddings model.
        test_connection: Tests the connection to the Hugging Face Embeddings model.

    """

    def __init__(self, config) -> None:
        # self.model = SentenceTransformer(model_name)
        super().__init__(model=str(config["MODEL_NAME"]), infinity_api_url=str(config["INFINITY_API_URL"]))

    # @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(1))
    def get_embeddings(self, query: str) -> list:
        """Retrieve embeddings for a given query using the BERT-based model.

        Args:
        ----
            query (str): The query for which embeddings need to be generated.

        Returns:
        -------
            str: The embeddings generated for the given query.

            str: The embeddings generated for the given query.

        """
        return self.embed_query(query)
        return self.embed_query(query)

    def test_connection(self: DzHuggingFaceEmbeddings) -> bool:
        """Test the connection to the Hugging Face Embeddings model.
    def test_connection(self: DzHuggingFaceEmbeddings) -> bool:
        """Test the connection to the Hugging Face Embeddings model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.


        """
        return bool(self.get_embeddings("what"))


        return bool(self.get_embeddings("what"))

