"""A class for interacting with the Google Generative AI chat model."""
from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI

from src.backend.core.generator import AbstractGenrator
from src.backend.core.mixin_text_connection import MixinTestConnection


class DzChatGoogleGenerativeAI(AbstractGenrator,MixinTestConnection,\
    ChatGoogleGenerativeAI):
    """A class for interacting with the Google Generative AI chat model.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the generator, \
        and ChatGoogleGenerativeAI
    for interfacing with the Google Generative AI chat model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GENERATOR', 'API_KEY', 'MODEL_NAME', 'TEMPERATURE',
            and 'MAX_TOKENS' necessary for initializing the \
                ChatGoogleGenerativeAI instance.

    Attributes:
    ----------
        None

    Methods:
    -------
    __init__: Initializes the DzChatGoogleGenerativeAI instance\
        with the provided configuration.
    generate_response: Generates a response based on the input text.
    test_connection: Tests the connection to the Google Generative AI chat model.

    """

    def __init__(self: DzChatGoogleGenerativeAI, config: dict) -> None:

        platform = config["PLATFORM"]

        model_name = config["GENERATOR"]["MODEL_NAME"]
        api_key = config[platform]["API_KEY"]
        temperature=config["GENERATOR"]["TEMPERATURE"]
        max_tokens = config["GENERATOR"]["MAX_TOKENS"]
        super().__init__(google_api_key=api_key,model=model_name,\
                            temperature=temperature,
                            max_output_tokens=max_tokens)

    def generate_response(self: DzChatGoogleGenerativeAI, input_text: str) -> str:
        """Generate a response based on the input text.

        Args:
        ----
            input_text (str): The input text for which a response needs to be generated.

        Returns:
        -------
            str: The generated response.

        """
        return self.predict(input_text)

    def test_connection(self: DzChatGoogleGenerativeAI) -> bool:
        """Test the connection to the Google Generative AI chat model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is aws?"))
