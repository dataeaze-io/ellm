"""An abstract base class defining the interface for response generation."""

from __future__ import annotations

from abc import ABC, abstractmethod


class AbstractGenrator(ABC):
    """An abstract base class defining the interface for response generation.

    This class defines a common interface for generating responses from input text.

    Methods
    -------
        generate_response: Abstract method to be \
            implemented by subclasses for generating responses.

    """

    @abstractmethod
    def generate_response(self: AbstractGenrator, input_text: str,
                          input_image_url:str=None, input_image_data=None, response_format=None) -> str:
        """Generate a response for the given input text.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response for the given input text.

        """
