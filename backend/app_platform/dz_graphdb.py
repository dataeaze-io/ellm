from abc import ABC, abstractmethod
from neo4j import GraphDatabase
import importlib
# from backend import config as cfg

class AbstractGraphDB(ABC):
    @abstractmethod
    def close(self):
        pass
    
    @abstractmethod
    def session(self):
        pass


class Neo4jDB(AbstractGraphDB):
    def __init__(self, config):
        self.uri = config.NEO4J_URI
        self.username = config.NEO4J_USERNAME
        self.password = config.NEO4J_PASSWORD
        self.graph_driver = GraphDatabase.driver(self.uri, auth=(self.username, self.password))
        # print('Neo4jDB')
    
    def close(self):
        # print("neo4j_driver_close")
        self.graph_driver.close()
        
    def session(self,query):
        with self.graph_driver.session() as session:
            result = session.run(query)
            
        return result
        
        
class AWSGraphDatabaseDB(AbstractGraphDB):
    def __init__(self, uri, username, password):
        self._driver = GraphDatabase.driver(uri, auth=(username, password))
        print('AWSGraphDatabaseDB')
    
    def close(self):
        print("AWSGraphDatabaseDB_driver_close")
        self._driver.close()
    
    def session(self):
        print("AWSGraphDatabaseDB_driver_close")
        return self._driver.session()
    
        
class DZGraphDatabaseHandler():
    
    def __init__(self,config):
        self.graph_database = str(config.GRAPH_DB).capitalize() + 'DB'
        self.service = getattr(importlib.import_module(__name__), self.graph_database)
        self._driver = self.service(config)
            
    def close(self):
        self._driver.close()
        # print("dz_driver_close")
        
    def session(self):
        # print('dz_session')
        return self._driver.session()
        
    

        

    