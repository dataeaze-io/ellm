from abc import ABC, abstractmethod
from langchain.embeddings import HuggingFaceEmbeddings
from sentence_transformers import SentenceTransformer
import importlib


class AbstractEmbeddingModel(ABC):
    @abstractmethod
    def load(self):
        pass
    
    @abstractmethod
    def get_embedding(self):
        pass

class HuggingfaceEmbeddingModel(AbstractEmbeddingModel):
    def __init__(self, config):
        self.embedding_model_name = config.EMB_MODEL_NAME
        # print(self.model_name)
        # print('HuggingFaceEmbeddingModel')

    def load(self):
        # print("embedding_model_loaded")
        embedding_model = HuggingFaceEmbeddings(model_name =self.embedding_model_name,model_kwargs = {"device" : "cpu"})
        return embedding_model
    
    def get_embedding(self,chunk_texts):
        SentenceTransformer(self.embedding_model_name)
        model = self.load()
        chunk_vectors = model.encode(chunk_texts)
        return chunk_vectors
    
class AzureEmbeddingModel(AbstractEmbeddingModel):
    def __init__(self, config):
        self.model_name = config.EMB_MODEL_NAME
        # print(self.model_name)
        # print('HuggingFaceEmbeddingModel')

    def load(self):
        embedding_model = HuggingFaceEmbeddings(model_name =self.model_name,model_kwargs = {"device" : "cpu"})
        return embedding_model
        # print("embedding_model_loaded")
#         self.embedding_model = HuggingFaceEmbeddings(self.model_name)
#         return self.embedding_model
    
# class AzureEmbeddingModel(AbstractEmbeddingModel):
#     def __init__(self, config):
#         self.model_name = config.EMB_MODEL_NAME
#         # print(self.model_name)
#         # print('HuggingFaceEmbeddingModel')

#     def load(self):
#         # print("embedding_model_loaded")
#         self.embedding_model = HuggingFaceEmbeddings(self.model_name)
#         return self.embedding_model
        # print("embedding_model_loaded")
        # pass
        # return 
        
    def get_embedding(self):
        pass
    
    

class DZEmbeddingModel():
    def __init__(self, config):
        self.embedding_name = str(config.EMBEDDER)
        self.service = getattr(importlib.import_module(__name__), self.embedding_name)
        self._embedding_model = self.service(config)
        
    def load(self):
        # print("dz_embedding_model")
        return self._embedding_model.load()
    
    def get_embedding(self):
        return self._embedding_model.get_embedding()
        

