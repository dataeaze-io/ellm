"""A class for interacting with the FAISS vector search engine."""

from __future__ import annotations

import pickle
from pathlib import Path

import faiss
from backend.core.mixin_text_connection import MixinTestConnection
from backend.core.vectordb import AbstractVectorDB
from langchain_community.vectorstores import FAISS


class DzFaiss(AbstractVectorDB,MixinTestConnection,FAISS):
    """A class for interacting with the FAISS vector search engine.

    This class inherits from AbstractVectorDB for general vector database functionality,
    MixinTestConnection for testing connection to \
        the database, and FAISS for interfacing
    with the FAISS vector search engine.

    Attributes
    ----------
    folder_path (str): The folder path where the FAISS \
        index and pickle file are located.

    Methods
    -------
    __init__: Initializes the DzFaiss instance with the provided configuration.
    query_similarity_search_with_score: Executes a similarity search query with scores.
    test_connection: Tests the connection to the FAISS vector search engine.

    """

    def __init__(self: DzFaiss,config: dict,embeddings: callable) -> None:
        """Initialize the DzFaiss instance.

        Args:
        ----
        config (dict): A dictionary containing configuration parameters.
        embeddings (callable): A model for generating embeddings.

        """
        index_name = config["VECTOR"]["INDEX_NAME"]
        self.folder_path = config["VECTOR"]["INDEX_PATH"]
        path = Path(self.folder_path)

        index = faiss.read_index(
            str(path / f"{index_name}.faiss"))

        with Path.open(path / f"{index_name}.pkl", "rb") as f:
            docstore, index_to_docstore_id = pickle.load(f)

        super().__init__(embeddings, index, docstore, index_to_docstore_id)

    def query_similarity_search_with_score(self:DzFaiss,query: str,k: int = 4) -> list:
        """Execute a similarity search query with scores.

        Args:
        ----
        query (str): The query for which similarity search needs to be performed.
        k (int, optional): The number of results to return. Defaults to 4.

        Returns:
        -------
            list: A list of documents with scores.

        """
        return self.similarity_search_with_score(query,k)

    def test_connection(self:DzFaiss) -> bool:
        """Test the connection to the FAISS vector search engine.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.query_similarity_search_with_score("what \
            is credit card?", k=1))

