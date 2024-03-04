from abc import ABC, abstractmethod

class AbstractGraphDB(ABC):
    
    @abstractmethod
    def run_query(self):
        pass