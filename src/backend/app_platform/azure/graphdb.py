"""A class for interacting with the Neo4j Graph Database."""

from __future__ import annotations

# from langchain_community.graphs.neo4j_graph import Neo4jGraph
from neo4j import GraphDatabase
from pathlib import Path
from tqdm import tqdm
from src.backend.core.graphdb import AbstractGraphDB
from src.backend.core.mixin_text_connection import MixinTestConnection
from src.backend.utils.tracer import trace_datapipeline

class DzNeo4jGraph(AbstractGraphDB,MixinTestConnection):
    """A class for interacting with the Neo4j Graph Database.

    This class inherits from AbstractGraphDB for general graph database functionality,
    MixinTestConnection for testing connection to the database, and Neo4jGraph for
    interfacing with the Neo4j Graph Database.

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
        run_query: Executes a Cypher query on the Neo4j Graph Database.
        test_connection: Tests the connection to the Neo4j Graph Database.

    """

    def __init__(self: DzNeo4jGraph, config: dict) -> None:

        platform_name  = config["PLATFORM"]
        db_type  = config["GRAPH_DB"].upper()
        password_type = db_type + "_PASSWORD"
        db_name = db_type + "_GRAPH"

        url=config[db_name]["URL"]
        username=config[db_name]["USERNAME"]
        password=config[platform_name][password_type]
        self.driver=GraphDatabase.driver(url,auth=(username,password))

        # super().__init__(url=url,username=username,password=password)
    
    def run_query(self: DzNeo4jGraph, query: str, params: dict = None) -> list:
        """Execute a Cypher query on the Neo4j Graph Database.

        Args:
        ----
            query (str): The Cypher query to be executed.

        Returns:
        -------
            list: A list of dictionaries representing the query results.

        """
        with self.driver.session() as session:
            if params:
                result = session.run(query, params)
                data = result.data()  # This consumes the result
            else:
                result = session.run(query)
                data = result.data()

        return data

    def test_connection(self: DzNeo4jGraph) -> bool:
        """Test the connection to the Neo4j Graph Database.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        try:
            results = self.run_query("MATCH (n) RETURN COUNT(n) AS count")
            return bool(results)
        except Exception:
            print("Connection test failed")
            return False

    @trace_datapipeline(phase="data_ingestion")
    def check_graphdb_health(self, id_list):
        try:

            failed_list = []
            succeeded_list = []
            if isinstance(id_list,list):
                all_doc_ids_ingested = id_list
            else:
                ingested_ids_path = Path(id_list)
                all_doc_ids_ingested = ingested_ids_path.read_text().strip().split("\n")

            with self.driver.session() as session:
                for i in tqdm(all_doc_ids_ingested, total=len(all_doc_ids_ingested)):
                    result = session.run(f"match (n) where n.id='{i}' return n")
                    data = result.data()
                    if len(data) < 1:
                        failed_list.append(i)
                    else:
                        succeeded_list.append(i)
            
            final_dict = {'failed_ids':failed_list, 'failed_count':len(failed_list), 'successful_documents':succeeded_list,'success_count':len(succeeded_list)}

            return final_dict
        except Exception as e:
            raise Exception(f"Error checking graph database health: {e}")

    # def run_query(self: DzNeo4jGraph,query: str) -> list:
    #     """Execute a Cypher query on the Neo4j Graph Database.

    #     Args:
    #     ----
    #         query (str): The Cypher query to be executed.

    #     Returns:
    #     -------
    #         list: A list of dictionaries representing the query results.

    #     """
    #     with self.driver.session() as session:
    #         result=session.run(query)
    
            
    #     return result.data()
    #     # return self.query(query)


    # def test_connection(self: DzNeo4jGraph) -> bool:
    #     """Test the connection to the Neo4j Graph Database.

    #     Returns
    #     -------
    #         bool: True if connection succeeded, False otherwise.

    #     """
    #     return bool(self.run_query("MATCH (n) RETURN COUNT(n) AS count"))

