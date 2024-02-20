from domain.domain import DZDomain
from app_platform.dz_vectordb import AbstractVectorDB
from app_platform.dz_embedding_model import DZEmbeddingModel

class DZComplieaze(DZDomain):


    def get_vector_db(self, session,vector_db: AbstractVectorDB, embedding_model: DZEmbeddingModel):
        if session['topic'] == 'global':
            vector_db_handler = vector_db.load(db_path="/home/user/LLM/dz/compliance_db1", embedding_model=embedding_model)
        elif session['topic'] == "Accounting Standards":
            vector_db_handler = vector_db.load(db_path="/home/user/LLM/dz/compliance_db1", embedding_model=embedding_model)
        elif session['topic'] == "Credit card":
            vector_db_handler = vector_db.load(db_path="/home/user/LLM/dz/compliance_db1", embedding_model=embedding_model)
        elif session['topic'] == "Asset Liability Management":
            vector_db_handler = vector_db.load(db_path="/home/user/LLM/dz/compliance_db1", embedding_model=embedding_model)
        return vector_db_handler
    
