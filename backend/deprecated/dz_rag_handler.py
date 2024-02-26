import importlib
from app_platform.RAG.langchain_chat_rag import DZLangchainChatRAG
from app_platform.retrieve.retrieve import DZAbstractRetrieve
from app_platform.generate.generate import DZAbstractGenerate

class DZRAGHandler():
    
    def __init__(self, config):
                
        self.rag = str(config.RAG_MANAGER)
        self.rag_manager = getattr(importlib.import_module(__name__), self.rag)
        self._driver = self.rag_manager()
              
    def rag_handler(self, vector_db, chat_history, question: str, retriever: DZAbstractRetrieve, generator: DZAbstractGenerate):
        return self._driver.rag_handler(vector_db, chat_history, question,retriever, generator)



