"""An abstract base class defining the interface for embeddings generation."""

from __future__ import annotations

from abc import ABC, abstractmethod


class AbstractEmbeddings(ABC):
    """An abstract base class defining the interface for embeddings generation.

    This class defines a common interface for generating embeddings from text.

    Methods
    -------
        get_embeddings: Abstract method to be implemented\
            by subclasses for generating embeddings.

    """

    @abstractmethod
    def get_embeddings(self: AbstractEmbeddings, query: str) -> str:
        """Generate embeddings for the given query.

        Args:
        ----
            query (str): The input text for which embeddings need to be generated.

        Returns:
        -------
            str: The embeddings generated for the given query.

        """
