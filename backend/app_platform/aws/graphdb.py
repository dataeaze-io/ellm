from backend.core.graphdb import AbstractGraphDB
from neo4j import GraphDatabase

class DzNeptuneDB(AbstractGraphDB):
    
    def __init__(self, config):

        platform_name  = config['PLATFORM']
        
        url=  "bolt://" + config['GRAPH']['URL'] + ":8182"
        username=config['GRAPH']['USERNAME']
        password=config[platform_name]['NEO4J_PASSWORD']
        
        self.driver = GraphDatabase.driver(url, auth=(username, password), encrypted=True)
        self.driver.verify_connectivity()
        
        # super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        try:
            # print("GraphDB Query: ", query, flush=True)
            eager_rec = self.driver.execute_query(query)
            res = [dict(r) for r in eager_rec.records]  
            # print("GraphDB Response: ", res, flush=True)
            return res
        except Exception as e:
            print("GraphDB Error: ", e)
            