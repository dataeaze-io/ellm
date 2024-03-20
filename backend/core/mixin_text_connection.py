"""An abstract base class defining the interface for testing connection."""

from __future__ import annotations

from abc import ABC, abstractmethod


class MixinTestConnection(ABC):
    """An abstract base class defining the interface for testing connection.

    This class defines a common interface for testing connection to a service.

    Methods
    -------
        test_connection: Abstract method to be \
            implemented by subclasses for testing connection.

    """

    @abstractmethod
    def test_connection(self: MixinTestConnection) -> bool:
        """Test the connection to a service.

        Returns
        -------
            bool: True if the connection is successful, False otherwise.

        """
