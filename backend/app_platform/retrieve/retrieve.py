

from abc import ABC, abstractmethod

class DZAbstractRetrieve(ABC):

    @abstractmethod
    def retrieve_chunks(self, **kwargs):
        pass









