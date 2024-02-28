from abc import ABC, abstractmethod
# from flask import Flask

class DZApplication(ABC):

    
    @abstractmethod
    def register_routes(self):
        pass


    # @abstractmethod
    # def login(self):
    #     pass
    
    # @abstractmethod
    # def authorize(self):
    #     pass

    # @abstractmethod  
    # def logout(self):
    #     pass

    # @abstractmethod
    # def get_response(self):
    #     pass

   

