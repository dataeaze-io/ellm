from backend.core.graphdb import AbstractGraphDB
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.graphs.neo4j_graph import Neo4jGraph

class DzNeo4jGraph(AbstractGraphDB,MixinTestConnection,Neo4jGraph):
    """
    A class for interacting with the Neo4j Graph Database.

    This class inherits from AbstractGraphDB for general graph database functionality
    and MixinTestConnection for testing connection to the database, and Neo4jGraph for 
    interfacing with the Neo4j Graph Database.

    Args:
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GRAPH', 'URL', 'USERNAME', and 'NEO4J_PASSWORD' necessary 
            for initializing the Neo4jGraph instance.

    Attributes:
        None

    Methods:
        __init__: Initializes the DzNeo4jGraph instance with the provided configuration.
        run_query: Executes a Cypher query on the Neo4j Graph Database.
        test_connection: Tests the connection to the Neo4j Graph Database.
    """
    def __init__(self, config):
        """
        Initialize the DzNeo4jGraph instance.

        Args:
            config (dict): A dictionary containing configuration parameters.
        """
        
        platform_name  = config['PLATFORM']
        
        url=config['GRAPH']['URL']
        username=config['GRAPH']['USERNAME']
        password=config[platform_name]['NEO4J_PASSWORD']
        
        super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        """
        Execute a Cypher query on the Neo4j Graph Database.

        Args:
            query (str): The Cypher query to be executed.

        Returns:
            list: A list of dictionaries representing the query results.
        """
        try:
            res = self.query(query)
            return res
        except Exception as e:
            print("GraphDB Error: ", e)
            
            
    def test_connection(self):
        """
        Test the connection to the Neo4j Graph Database.

        Returns:
            bool: True if connection succeeded, False otherwise.
        """
        try:
            if bool(self.query("MATCH (n) RETURN COUNT(n) AS count")):
                print("Connection to Neo4j Graph Database succeed")
                return True
        except Exception as e:
            print("Connection to Neo4j Graph Database failed:Please check your config file credentials", e)
            return False
        
            