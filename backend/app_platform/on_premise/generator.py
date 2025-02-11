"""A class for interacting with the OpenAI Chat model."""
from __future__ import annotations

from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.chat_models import ChatOpenAI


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

    def __init__( self: DzChatOpenAI, config: dict, model_name: str = "") -> None:
        platform_name = config["PLATFORM"]
        open_ai_key = config[platform_name]["OPENAI_API_KEY"]
        temperature = config["GENERATOR"]["TEMPERATURE"]
        max_tokens = config["GENERATOR"]["MAX_TOKENS"]
        base_url = config["GENERATOR"]["BASE_URL"]
        if model_name != "":
            pass
        else:
            model_name = config["GENERATOR"]["MODEL_NAME"]
        super().__init__(
            openai_api_key=open_ai_key,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
        )

    def generate_response(
        self: DzChatOpenAI, input_text: str = "", messages: list = []
    ) -> str:
        """Generate a response for the input text using the OpenAI Chat model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response from the OpenAI Chat model.

        """
        if isinstance(messages, list) and len(messages) != 0:
            res = self.invoke(messages)
        elif isinstance(input_text, str) and len(input_text) != 0:
            res = self.invoke(input_text)
        else:
            raise NotImplementedError("You should pass either messages or input_text")

        return res.content

    def test_connection(self: DzChatOpenAI) -> bool:
        """Test the connection to the OpenAI Chat model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is openai?"))




