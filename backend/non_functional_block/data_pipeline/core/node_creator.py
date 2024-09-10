from abc import ABC, abstractmethod


class DzNodeCreator(ABC):
    def __init__(self) -> None:
        pass

    @abstractmethod
    def create_node(self, **kwargs):
        pass