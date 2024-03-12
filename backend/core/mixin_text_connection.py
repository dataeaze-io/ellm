from abc import ABC, abstractmethod

class MixinTestConnection(ABC):
     
    @abstractmethod
    def test_connection(self):
        pass

