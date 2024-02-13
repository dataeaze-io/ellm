from abc import ABC, abstractmethod
from langchain.embeddings import HuggingFaceEmbeddings
import importlib

# from backend import config as cfg

class AbstractEmbeddingModel(ABC):
    @abstractmethod
    def load(self):
        pass
    
    def get_emb(self):
        pass

class HuggingfaceEmbeddingModel(AbstractEmbeddingModel):
    def __init__(self, config):
        self.model_name = config.EMB_MODEL_NAME
        # print(self.model_name)
        # print('HuggingFaceEmbeddingModel')

    def load(self):
        # print("embedding_model_loaded")
        self.embedding_model = HuggingFaceEmbeddings(self.model_name)
        return self.embedding_model
    
class AzureEmbeddingModel(AbstractEmbeddingModel):
    def __init__(self, config):
        self.model_name = config.EMB_MODEL_NAME
        # print(self.model_name)
        # print('HuggingFaceEmbeddingModel')

    def load(self):
        # print("embedding_model_loaded")
        self.embedding_model = HuggingFaceEmbeddings(self.model_name)
        return self.embedding_model
    
    

class DZEmbeddingModel():
    def __init__(self, config):
        self.embedding_name = str(config.EMBEDDER).capitalize() + 'EmbeddingModel'
        self.service = getattr(importlib.import_module(__name__), self.embedding_name)
        self._embedding_model = self.service(config)
        
    def load(self):
        print("dz_embedding_model")
        return self._embedding_model

# print(cfg.EMB_MODEL_NAME)
# # embedding_model = HuggingFaceEmbeddings(model_name=cfg.EMB_MODEL_NAME)
# # print(embedding_model)
# emb = DZEmbeddingModel(cfg)
# print(emb.load())
