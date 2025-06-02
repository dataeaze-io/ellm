
# from sentence_transformers import SentenceTransformer
from backend.core.embedding import AbstractEmbeddings
from backend.core.mixin_text_connection import MixinTestConnection
# from langchain_huggingface import HuggingFaceEmbeddings
# from langchain_openai import OpenAIEmbeddings
from langchain.embeddings.infinity import InfinityEmbeddings


from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
)
class DzBertEmbeddings(AbstractEmbeddings,MixinTestConnection,InfinityEmbeddings):
    """A class for generating text embeddings using a BERT-based model.

    This class inherits from AbstractEmbeddings for general embedding functionality,
    and MixinTestConnection for testing connection to the embedding model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'MODEL_NAME' which specifies the pre-trained BERT model to use.

    Attributes:
    ----------
        model (SentenceTransformer): The BERT-based embedding model.

    Methods:
    -------
        __init__: Initializes the DzBertEmbeddings instance with the provided configuration.
        get_embeddings: Retrieves embeddings for a given query.
        test_connection: Tests the connection to the BERT embedding model.
    """

    def __init__(self, config) -> None:
        model_name: str = str(config["MODEL_NAME"])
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
            list: The embeddings generated for the given query.
        """
        return self.embed_query(query)#self.encode(query, convert_to_numpy=True).tolist()

    def test_connection(self) -> bool:
        """Test the connection to the BERT embedding model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.
        """
        try:
            test_embedding = self.get_embeddings("test")
            return bool(test_embedding)
        except Exception:
            return False