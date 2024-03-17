from abc import ABC, abstractmethod
from typing import NoReturn


class DzChatBot(ABC):

    def __init__(self) -> None:
        pass

    @abstractmethod
    def register_routes(self) -> NoReturn:
        raise NotImplementedError

    @abstractmethod
    def register_commands(self) -> NoReturn:
        raise NotImplementedError

    @abstractmethod
    def register_command_routes(self) -> NoReturn:
        raise NotImplementedError
