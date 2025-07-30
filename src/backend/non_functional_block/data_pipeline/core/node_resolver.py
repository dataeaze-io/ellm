from abc import ABC, abstractmethod


class DzNodeResolver(ABC):
    def __init__(self) -> None:
        pass

    @abstractmethod
    def resolve_nodes(self, **kwargs):
        pass