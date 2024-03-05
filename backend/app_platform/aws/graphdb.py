from backend.core.graphdb import AbstractGraphDB
from neo4j import GraphDatabase

class DzNeptuneDB(AbstractGraphDB):
    
    def __init__(self, config):

        platform_name  = config['PLATFORM']
        
        url=  "bolt://" + config['GRAPH']['URL'] + ":8182"
        username=config['GRAPH']['USERNAME']
        password=config[platform_name]['NEO4J_PASSWORD']
        
        self.driver = GraphDatabase.driver(url, auth=(username, password), encrypted=True)
        
        # super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        return self.driver.query(query)
            