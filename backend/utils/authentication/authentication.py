from abc import ABC, abstractmethod

class DZAbstractAuthentication(ABC):
    
    @abstractmethod
    def login(self, **kwargs):
        pass

    @abstractmethod
    def logout(self, **kwargs):
        pass

    @abstractmethod
    def authorize(self, **kwargs):
        pass

    @abstractmethod
    def register_routes(self):
        pass

        