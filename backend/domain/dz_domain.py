import importlib
from domain.complieaze import DZComplieaze

class DZDomainHandler():
    
    def __init__(self, config, session,vector_db, embedding_model):
                
        self.domain_name = str(config.DOMAIN)
        self.domain = getattr(importlib.import_module(__name__), self.domain_name)
        self._driver = self.domain()
        self.session = session
        self.vector_db = vector_db
        self.embedding_model = embedding_model
              
    def get_vector_db(self):
        return self._driver.get_vector_db(self.session,self.vector_db, self.embedding_model)
