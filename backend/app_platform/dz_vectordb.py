from abc import ABC, abstractmethod
from neo4j import GraphDatabase
from langchain.vectorstores import FAISS

# from backend import config as cfg

class AbstractGraphDB(ABC):
    @abstractmethod
    def close(self):
        pass
    
    @abstractmethod
    def session(self):
        pass


class FasissVectorDB(AbstractGraphDB):
    def __init__(self, uri, username, password):
        vectordb = FAISS.load_local(cfg.DB_FAISS_PATH, embedding_model)
        print('Neo4jDB')
    
    def close(self):
        print("neo4j_driver_close")
        self._driver.close()
        
    def session(self):
        print("neo4j_session")
        return self._driver.session()
        
        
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
        


class DZGraphDB():
    
    def __init__(self,config):
        self._uri = config.NEO4J_URI
        self._username = config.NEO4J_USERNAME
        self._password = config.NEO4J_PASSWORD
        
        if config.SERVICE.upper() == "AZURE":
            self._driver = Neo4jDB(self._uri,self._username,self._password)
             
        if config.SERVICE.upper() == "AWS":
            self._driver = AWSGraphDatabaseDB(self._uri,self._username,self._password)
            
    def close(self):
        # self._driver.close()
        print("dz_driver_close")
        
    def session(self):
        print('dz_session')
        return self._driver.session()
        
    
# vector = DZGraphDB(cfg)
# print(vector.session())
        

    