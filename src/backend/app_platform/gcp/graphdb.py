"""A class for interacting with the Neo4j Graph database."""
from __future__ import annotations

from langchain_community.graphs.neo4j_graph import Neo4jGraph

from src.backend.core.graphdb import AbstractGraphDB
from src.backend.core.mixin_text_connection import MixinTestConnection


class DzNeo4jGraph(AbstractGraphDB,MixinTestConnection,Neo4jGraph):
    """A class for interacting with the Neo4j Graph database.

    This class inherits from AbstractGraphDB for general graph database functionality,
    MixinTestConnection for testing connection to the database, and Neo4jGraph
    for interfacing with the Neo4j Graph database.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GRAPH', 'URL', 'USERNAME', and 'NEO4J_PASSWORD' necessary
            for initializing the Neo4jGraph instance.

    Attributes:
    ----------
    None

    Methods:
    -------
    __init__: Initializes the DzNeo4jGraph instance with the provided configuration.
    run_query: Runs a query on the Neo4j Graph database.
    test_connection: Tests the connection to the Neo4j Graph database.

    """

    def __init__(self: DzNeo4jGraph, config: dict) -> None:

        platform_name  = config["PLATFORM"]

        url=config["GRAPH"]["URL"]
        username=config["GRAPH"]["USERNAME"]
        password=config[platform_name]["NEO4J_PASSWORD"]

        super().__init__(url=url,username=username,password=password)

    def run_query(self: DzNeo4jGraph,query: str) -> list:
        """Execute a Cypher query on the Neo4j Graph Database.

        Args:
        ----
            query (str): The Cypher query to be executed.

        Returns:
        -------
            list: A list of dictionaries representing the query results.

        """
        return self.query(query)

    def test_connection(self: DzNeo4jGraph) -> bool:
        """Test the connection to the Neo4j Graph database.

        Returns
        -------
            bool: True if connection succeeded, \
                False if failed, None if an exception occurred.

        """
        return bool(self.query("MATCH (n) RETURN COUNT(n) AS count"))
