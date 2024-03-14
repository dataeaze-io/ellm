from backend.core.graphdb import AbstractGraphDB
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.graphs.neo4j_graph import Neo4jGraph

class DzNeo4jGraph(AbstractGraphDB,MixinTestConnection,Neo4jGraph):
    
    def __init__(self, config):
        
        platform_name  = config['PLATFORM']
        
        url=config['GRAPH']['URL']
        username=config['GRAPH']['USERNAME']
        password=config[platform_name]['NEO4J_PASSWORD']
        
        super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        try:
            res = self.query(query)
            return res
        except Exception as e:
            print("GraphDB Error: ", e)
            
            
    def test_connection(self):
        try:
            if bool(self.query("MATCH (n) RETURN COUNT(n) AS count")):
                print("Connection to Neo4j Graph Database succeed")
                return True
        except Exception as e:
            print("Connection to Neo4j Graph Database failed:Please check your config file credentials", e)
            return False
        
            