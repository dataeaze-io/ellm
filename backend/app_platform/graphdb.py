from abc import ABC, abstractmethod
# from neo4j import GraphDatabase
import importlib
# from backend import config as cfg

from abc import ABC, abstractmethod
from langchain_community.graphs.neo4j_graph import Neo4jGraph

class AbstractGraphDB(ABC):
    
    @abstractmethod
    def run_query(self):
        pass
    


class DZNeo4jDB(AbstractGraphDB,Neo4jGraph):
    
    def __init__(self, config):

        url=config['GRAPH']['URI']
        username=config['GRAPH']['USERNAME']
        password=config['ON_PREMISE']['NEO4J_PASSWORD']
        
        super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        return self.query(query)
            
        
class DZGraphDatabaseHandler():
    
    def __init__(self,config):
        
        
        self.graph_database = 'DZ' + str(config['GRAPH']['GRAPH_DATABASE']) + 'DB'
        self.service = getattr(importlib.import_module(__name__), self.graph_database)
        self._driver = self.service(config)
            
    def run_query(self, query):
        # print('dz_session')
        return self._driver.run_query(query)
        
    

        

    