from abc import ABC, abstractmethod

class DZAbstractGenerate(ABC):

    @abstractmethod
    def generate_response(self, input_text):
        pass



