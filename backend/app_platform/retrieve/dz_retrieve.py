import importlib
from app_platform.retrieve.langchain_faiss_retrieve import DZLangchainFAISSRetrieve

class DZRetrieveHandler():
    
    def __init__(self, config):
                
        self.retriever = str(config.RETRIEVER)
        self.retrieve = getattr(importlib.import_module(__name__), self.retriever)
        self._driver = self.retrieve()
              
    def retrieve_chunks(self, **kwargs):
        return self._driver.retrieve_chunks(**kwargs)