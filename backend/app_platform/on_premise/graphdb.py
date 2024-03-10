from backend.core.graphdb import AbstractGraphDB
from langchain_community.graphs.neo4j_graph import Neo4jGraph

class DzNeo4jGraph(AbstractGraphDB,Neo4jGraph):
    
    def __init__(self, config):
        
        platform_name  = config['PLATFORM']
        
        url=config['GRAPH']['URL']
        username=config['GRAPH']['USERNAME']
        password=config[platform_name]['NEO4J_PASSWORD']
        
        super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        try:
            # print("GraphDB Query: ", query, flush=True)
            res = self.query(query)
            # print("GraphDB Response: ", res, flush=True)
            # print("GraphDB Response Type: ", type(res), flush=True)

            return res
        except Exception as e:
            print("GraphDB Error: ", e)
        
            