"""A class for interacting with the Neptune Graph Database."""

from __future__ import annotations

from backend.core.graphdb import AbstractGraphDB
from backend.core.mixin_text_connection import MixinTestConnection
from neo4j import GraphDatabase
from typing import Optional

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

        platform_name:str  = str(config["PLATFORM"]).upper()
        regulator:str = str(config["REGULATOR"]).upper()
        db_type:str = str(config["GRAPH_DB"]).upper()
        password_type:str = db_type + "_PASSWORD"
        url_name = regulator + "_URL"
        db_name = db_type + "_GRAPH"
        url:str = str(config[db_name][url_name])
        port:str = str(config[db_name]["PORT"])
        bolt_url=  "bolt://" + url + port
        __username:str = str(config[db_name]["USERNAME"])
        __password:str = str(config[platform_name][password_type])
        print(bolt_url, __username, __password, flush=True)
        
        self.driver = GraphDatabase.driver(bolt_url, \
            auth=(__username, __password), encrypted=True)

    def run_query(self: DzNeptuneDB,query: str, parameters:Optional [dict] = None) -> list:
        """Execute a query on the Neptune Graph Database.

        Args:
        ----
            query (str): The Cypher query to be executed.

        Returns:
        -------
            list: A list of dictionaries representing the query results.

        """
        eager_rec = self.driver.execute_query(query, parameters_= parameters)
        return [dict(r) for r in eager_rec.records]

    def test_connection(self: DzNeptuneDB) -> bool:
        """Test the connection to the Neptune Graph Database.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        with self.driver.session() as session:
            return bool(session.run("MATCH (n) RETURN COUNT(n) AS count"))

