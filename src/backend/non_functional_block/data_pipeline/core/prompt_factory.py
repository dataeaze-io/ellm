from abc import ABC, abstractmethod

class DzPromptFactory(ABC):

    @abstractmethod
    def get_prompts(self,cfg):
        pass
