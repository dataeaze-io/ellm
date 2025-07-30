"""An abstract base class defining the interface for chat bot."""

from abc import ABC, abstractmethod
from typing import NoReturn


class DzChatBot(ABC):
    """Abstract base class for a chat bot.

    Defines methods to be implemented by subclasses for registering routes and commands.
    """

    @abstractmethod
    def register_routes(self: "DzChatBot") -> NoReturn:
        """Abstract method to be implemented by subclasses for registering routes.

        Raises
        ------
            NotImplementedError: When the method is not implemented in a subclass.

        """
        raise NotImplementedError

    @abstractmethod
    def register_commands(self: "DzChatBot") -> NoReturn:
        """Abstract method to be implemented by subclasses for registering commands.

        Raises
        ------
            NotImplementedError: When the method is not implemented in a subclass.

        """
        raise NotImplementedError

    @abstractmethod
    def register_command_routes(self: "DzChatBot") -> NoReturn:
        """Abstract method to be implemented for registering command routes.

        Raises
        ------
            NotImplementedError: When the method is not implemented in a subclass.

        """
        raise NotImplementedError
