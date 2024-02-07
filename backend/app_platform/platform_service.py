from abc import ABC, abstractmethod

# import backend.config as conf
from langchain.chat_models import ChatOpenAI
from neo4j import GraphDatabase

from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, create_engine, Index
from sqlalchemy.dialects.postgresql import JSONB

from app_platform.dz_graphdb import DZGraphDB

# Define an abstract class representing a dependency
class PlatformService(ABC):
    @abstractmethod
    def dz_llm(self):
        pass
    
    @abstractmethod
    def dz_rdbms_db(self):
        pass
    
    @abstractmethod
    def dz_graph_db(self):
        pass
    
class AWS_Service(PlatformService):
    def __init__(self,config) -> None:
        super().__init__()    
        self.cfg  = config
        # Simulate sending an email
        print(f"Selected service: AWS")
        
        dz_llm = ChatOpenAI()
        
    def dz_llm(self):
        
        llm = ChatOpenAI(
                model_name=self.cfg.MODEL_PATH,
                temperature=0.01,
                openai_api_key=self.cfg.OPENAI_KEY,
                openai_organization = self.cfg.ORG_ID,
                max_tokens=512,
            )
        return llm
    
    def dz_rdbms_db(self):
        engine = create_engine(f"{self.cfg.DB_URL}/{self.cfg.Table_name}")
        print(f"{self.cfg.DB_URL}/{self.cfg.Table_name}")
        Session = sessionmaker(bind=engine)
        # Base = declarative_base()
        return Session
    
    def dz_graph_db(self):
        # neo4j_driver = GraphDatabase.driver(self.cfg.NEO4J_URI,auth=(self.cfg.NEO4J_USERNAME, self.cfg.NEO4J_PASSWORD))
        driver = DZGraphDB(self.cfg)
        return driver

class Azure_Service(PlatformService):
    def __init__(self,config) -> None:
        super().__init__()
        
        self.cfg  = config

        # Simulate sending an SMS
        print(f"Selected service: Azure")
        
    def dz_llm(self):
        
        llm = ChatOpenAI(
                model_name=self.cfg.MODEL_PATH,
                temperature=0.01,
                openai_api_key=self.cfg.OPENAI_KEY,
                openai_organization = self.cfg.ORG_ID,
                max_tokens=512,
            )
        return llm
    
    def dz_rdbms_db(self):
        engine = create_engine(f"{self.cfg.DB_URL}/{self.cfg.Table_name}")
        print(f"{self.cfg.DB_URL}/{self.cfg.Table_name}")
        Session = sessionmaker(bind=engine)
        # Base = declarative_base()
        return Session
    
    def dz_graph_db(self):
        # neo4j_driver = GraphDatabase.driver(self.cfg.NEO4J_URI,auth=(self.cfg.NEO4J_USERNAME, self.cfg.NEO4J_PASSWORD))
        driver = DZGraphDB(self.cfg)
        return driver
        
# High-level module depending on abstraction
class DzPlaformClient:
    def __init__(self, platform_service: PlatformService):
        self.platform_service = platform_service

    def dz_llm(self):
        llm = self.platform_service.dz_llm()
        return llm
    
    def dz_rdbms_db(self):
        pass
    
    def dz_graph_db(self):
        graph_driver = self.platform_service.dz_graph_db
        return graph_driver
    
    def dz_vector_db(self):
        pass
        

        
    
        


# aws_service = AWS_Service(conf)
# azure_service = Azure_Service(conf)

# client1 = DzPlaformClient(aws_service)

# p = client1.dz_llm()
# print("********",p,"*********")

# client2 = DzPlaformClient(azure_service)
# client2.dz_llm()

# print(client1,client2)