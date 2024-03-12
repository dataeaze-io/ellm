from abc import ABC, abstractmethod

class AbstractEmbeddings(ABC):
     
    @abstractmethod
    def get_embeddings(self):
        pass
    
