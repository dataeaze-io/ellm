from backend.app_platform.core.embedding import AbstractEmbeddings
from langchain_community.embeddings import HuggingFaceEmbeddings

class DzHuggingFaceEmbeddings(AbstractEmbeddings,HuggingFaceEmbeddings):
    
    def __init__(self,config):
        super().__init__(model_name = config["EMBEDDING"]["MODEL_NAME"])

    def get_embeddings(self,query):
        return self.embed_query(query)