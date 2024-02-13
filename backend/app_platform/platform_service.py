# import backend.config as conf

import importlib

from app_platform.dz_graphdb import DZGraphDatabaseHandler
from app_platform.dz_vectordb import DZVectorDatabaseHandler
from app_platform.dz_embedding_model import DZEmbeddingModel
from app_platform.dz_rdbms import DZRelationalDatabaseHandler
# from app_platform.dz_generator import DZGenerator

# Define an abstract class representing a dependency

from abc import ABC, abstractmethod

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
    
    @abstractmethod
    def dz_vector_db(self):
        pass
    
    @abstractmethod
    def dz_embedding_model(self):
        pass
    
    
class AwsService(PlatformService):
    def __init__(self,config):   
        self.cfg  = config
                
    def dz_generator(self):
        # generator_model = DZGenerator()
        # return generator_model
        
        # llm = ChatOpenAI(
        #         model_name=self.cfg.MODEL_PATH,
        #         temperature=0.01,
        #         openai_api_key=self.cfg.OPENAI_KEY,
        #         openai_organization = self.cfg.ORG_ID,
        #         max_tokens=512,
        #     )
        # return llm
        pass
    
    def dz_rdbms_db(self):
        rdbms_db = DZRelationalDatabaseHandler(self.cfg)
        return rdbms_db
    
    def dz_graph_db(self):
        graph_driver = DZGraphDatabaseHandler(self.cfg)
        return graph_driver

    def dz_vector_db(self):
        vector_db = DZVectorDatabaseHandler(self.cfg,self.embedding_model)
        print("vector_db_azure")
        # print(vector_db.load())
        return vector_db.load()
    
    def dz_embedding_model(self):
        self.embedding_model = DZEmbeddingModel(self.cfg)
        return self.embedding_model

class AzureService(PlatformService):
    def __init__(self,config):
        self.config  = config
        
    def dz_generator(self):
        # generator_model = DZGenerator()
        # return generator_model
        pass
    
    def dz_rdbms_db(self):
        rdbms_db = DZRelationalDatabaseHandler(self.config)
        return rdbms_db
    
    def dz_graph_db(self):
        graph_driver = DZGraphDatabaseHandler(self.config)
        return graph_driver
    
    def dz_vector_db(self):
        vector_db = DZVectorDatabaseHandler(self.config,self.embedding_model)
        return vector_db.load_index()
    
    def dz_embedding_model(self):
        self.embedding_model = DZEmbeddingModel(self.config)
        return self.embedding_model

class DzPlaformClient:
    def __init__(self,config):
        self.config = config
        service_name = str(self.config.SERVICE).capitalize() + 'Service'
        self.service = getattr(importlib.import_module(__name__), service_name)
               
    def dz_generator(self):
        # generator_model = DZGenerator()
        # return generator_model
        pass
    
    def dz_rdbms_db(self):
        graph_db = self.service.dz_rdbms_db(self)
        return graph_db
    
    def dz_graph_db(self):
        graph_db = self.service.dz_graph_db(self)
        return graph_db
    
    def dz_vector_db(self):
        vector_db = self.service.dz_vector_db(self)
        return vector_db
    
    def dz_embedding_model(self):
        embedding_model = self.service.dz_embedding_model(self)
        return embedding_model

        
