"""An abstract base class defining the interface for a graph database."""
from __future__ import annotations

from abc import ABC, abstractmethod


class AbstractGraphDB(ABC):
    """An abstract base class defining the interface for  a graph database.

    This class defines a common interface for executing queries on a graph database.

    Methods
    -------
        run_query: Abstract method to be implemented by \
            subclasses for executing queries.

    """

    @abstractmethod
    def run_query(self: AbstractGraphDB, query: str) -> list:
        """Execute a query on the graph database.

        Args:
        ----
            query (str): The query to be executed.

        Returns:
        -------
            list: A list of dictionaries representing the query results.

        """
