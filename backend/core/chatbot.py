from abc import ABC, ABCMeta, abstractmethod


class DzChatBot(ABC):

    def __init__(self,):
        pass

    @abstractmethod
    def register_routes(self):
        raise NotImplementedError
    
    @abstractmethod
    def register_commands(self):
        raise NotImplementedError
    
    @abstractmethod
    def register_command_routes(self):
        raise NotImplementedError