"""A class for interacting with the Neptune Graph Database."""

from __future__ import annotations

import logging

from backend.core.graphdb import AbstractGraphDB
from backend.core.mixin_text_connection import MixinTestConnection
from neo4j import GraphDatabase

logging.basicConfig(level=logging.INFO)


class DzNeptuneDB(AbstractGraphDB,MixinTestConnection):
    """A class for interacting with the Neptune Graph Database.

    This class inherits from AbstractGraphDB for general \
        graph database functionality
    and MixinTestConnection for testing connection to the database.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'REGULATOR', 'GRAPH', and 'NEO4J_PASSWORD' necessary for
            initializing the NeptuneDB instance.

    Attributes:
    ----------
        driver (GraphDatabase.driver): A driver for the Neo4j database connection.

    Methods:
    -------
        __init__: Initializes the DzNeptuneDB instance with the provided configuration.
        run_query: Executes a query on the Neptune Graph Database.
        test_connection: Tests the connection to the Neptune Graph Database.

    """

    def __init__(self: DzNeptuneDB, config: dict) -> None:
        """Initialize the DzNeptuneDB instance.

        Args:
        ----
            config (dict): A dictionary containing configuration parameters.

        """
        platform_name  = config["PLATFORM"]
        regulator = config["REGULATOR"]
        url_name = regulator + "_URL"
        url = config["GRAPH"][url_name]

        bolt_url=  "bolt://" + url + ":8182"
        username=config["GRAPH"]["USERNAME"]
        password=config[platform_name]["NEO4J_PASSWORD"]

        self.driver = GraphDatabase.driver(bolt_url, \
            auth=(username, password), encrypted=True)

    def run_query(self: DzNeptuneDB,query: str) -> list:
        """Execute a query on the Neptune Graph Database.

        Args:
        ----
            query (str): The Cypher query to be executed.

        Returns:
        -------
            list: A list of dictionaries representing the query results.

        """
        eager_rec = self.driver.execute_query(query)
        return [dict(r) for r in eager_rec.records]

    def test_connection(self: DzNeptuneDB) -> bool:
        """Test the connection to the Neptune Graph Database.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        with self.driver.session() as session:
            return bool(session.run("MATCH (n) RETURN COUNT(n) AS count"))

