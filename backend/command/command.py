from abc import ABC, abstractmethod

class DZCommand(ABC):

    @abstractmethod
    def run(self, **kwargs):
        pass