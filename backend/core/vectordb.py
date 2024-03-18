"""An abstract base class defining the interface for a vector database."""
from __future__ import annotations

from abc import ABC, abstractmethod


class AbstractVectorDB(ABC):
    """An abstract base class defining the interface for a vector database.

    This class defines a common interface for performing \
        similarity search with scores
    on a vector database.

    Methods
    -------
        query_similarity_search_with_score: Abstract method \
            to be implemented by subclasses
            for performing similarity search with scores.

    """

    @abstractmethod
    def query_similarity_search_with_score(self: AbstractVectorDB, \
        query: str, k: int = 4) -> list:
        """Perform similarity search with scores on the vector database.

        Args:
        ----
            query (str): The query for which similarity search \
                needs to be performed.
            k (int): The number of top results to be returned.

        Returns:
        -------
            list: A list of dictionaries representing the top k results with scores.

        """
