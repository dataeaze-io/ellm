from abc import ABC, abstractmethod


class DzEdgeCreator(ABC):
    def __init__(self) -> None:
        pass

    @abstractmethod
    def create_edges(self, **kwargs):
        pass