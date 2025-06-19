"""A class for interacting with the OpenAI Chat model."""
from __future__ import annotations
from src.backend.core.generator import AbstractGenrator
from langchain_community.chat_models import ChatOpenAI
from pathlib import Path
import base64
import httpx
from langchain_core.messages import HumanMessage

from src.backend.core.mixin_text_connection import MixinTestConnection


class DzChatOpenAI(AbstractGenrator,MixinTestConnection,ChatOpenAI):
    """A class for interacting with the OpenAI Chat model.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and ChatOpenAI for
    interfacing with the OpenAI Chat model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'OPENAI_API_KEY', 'GENERATOR', 'MODEL_NAME', 'TEMPERATURE',
            and 'MAX_TOKENS' necessary for initializing the ChatOpenAI instance.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzChatOpenAI instance \
            with the provided configuration.
        generate_response: Generates a response for the input \
            text using the OpenAI Chat model.
        test_connection: Tests the connection to the OpenAI Chat model.

    """

    def __init__(self: DzChatOpenAI,config: dict) -> None:
    def __init__(self: DzChatOpenAI,config: dict) -> None:

        platform_name  = config["PLATFORM"]
        platform_name  = config["PLATFORM"]

        open_ai_key= config[platform_name]["OPENAI_API_KEY"]
        model_name = config["GENERATOR"]["MODEL_NAME"]
        open_ai_key= config[platform_name]["OPENAI_API_KEY"]
        model_name = config["GENERATOR"]["MODEL_NAME"]
        temperature = config["GENERATOR"]["TEMPERATURE"]
        max_tokens = config["GENERATOR"]["MAX_TOKENS"]
        super().__init__(openai_api_key=open_ai_key,
                         model_name=model_name,
                         temperature=temperature,
                         max_tokens=max_tokens)

    def generate_response(self: DzChatOpenAI, input_text: str) -> str:
        super().__init__(openai_api_key=open_ai_key,
                         model_name=model_name,
                         temperature=temperature,
                         max_tokens=max_tokens)

    def generate_response(self: DzChatOpenAI, input_text: str) -> str:
        """Generate a response for the input text using the OpenAI Chat model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response from the OpenAI Chat model.

        """
        return self.predict(input_text)
        return self.predict(input_text)

    def test_connection(self: DzChatOpenAI) -> bool:
        """Test the connection to the OpenAI Chat model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is openai?"))



        return bool(self.invoke("What is openai?"))



