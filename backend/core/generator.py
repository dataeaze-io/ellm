from abc import ABC, abstractmethod
class AbstractGenrator(ABC):
     
    @abstractmethod
    def generate_response(self):
        pass
