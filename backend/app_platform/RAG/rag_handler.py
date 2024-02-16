from abc import ABC, abstractmethod
from app_platform.retrieve.retrieve import DZAbstractRetrieve
from app_platform.generate.generate import DZAbstractGenerate
class DZAbstractRAG(ABC):

    @abstractmethod
    def rag_handler(self, vector_db, chat_history, question: str, retriever: DZAbstractRetrieve, generator: DZAbstractGenerate):
        pass









