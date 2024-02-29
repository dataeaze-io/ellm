from backend.app_platform.core.graphdb import AbstractGraphDB
from langchain_community.graphs.neo4j_graph import Neo4jGraph

class DzNeo4jGraph(AbstractGraphDB,Neo4jGraph):
    
    def __init__(self, config):

        url=config['GRAPH']['URI']
        username=config['GRAPH']['USERNAME']
        password=config['ON_PREMISE']['NEO4J_PASSWORD']
        
        super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        return self.query(query)
            