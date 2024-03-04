from abc import ABC, abstractmethod

class AbstractVectorDB(ABC):
         
    @abstractmethod
    def query_similarity_search_with_score(self):
        pass
    