"""A class for interacting with the Azure Chat OpenAI model."""
from __future__ import annotations

from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.chat_models.azure_openai import AzureChatOpenAI


class DzAzureChatOpenAI(AbstractGenrator,MixinTestConnection,AzureChatOpenAI):
    """A class for interacting with the Azure Chat OpenAI model.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and AzureChatOpenAI for
    interfacing with the Azure Chat OpenAI model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GENERATOR', 'AZURE_ENDPOINT', 'AZURE_KEY', 'AZURE_DEPLOYMENT',
            'OPENAI_API_VERSION', 'TEMPERATURE', and 'MAX_TOKENS' necessary
            for initializing the AzureChatOpenAI instance.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzAzureChatOpenAI \
            instance with the provided configuration.
        generate_response: Generates a response for the \
            input text using the Azure Chat OpenAI model.
        test_connection: Tests the connection to the Azure Chat OpenAI model.

    """

    def __init__(self:DzAzureChatOpenAI,config: dict) -> None:
        """Initialize the DzAzureChatOpenAI instance.

        Args:
        ----
            config (dict): A dictionary containing configuration parameters.

        """
        platform_name  = config["PLATFORM"]

        azure_endpoint = config["GENERATOR"]["AZURE_ENDPOINT"]
        azure_key = config[platform_name]["AZURE_KEY"]

        azure_deployment=config["GENERATOR"]["AZURE_DEPLOYMENT"]
        openai_api_version=config["GENERATOR"]["OPENAI_API_VERSION"]
        temperature = config["GENERATOR"]["TEMPERATURE"]
        max_tokens = config["GENERATOR"]["MAX_TOKENS"]


        super().__init__(azure_endpoint = azure_endpoint,
                         api_key=azure_key,
                         azure_deployment = azure_deployment,
                         openai_api_version=openai_api_version,
                         temperature=temperature,
                         max_tokens=max_tokens)

    def generate_response(self:DzAzureChatOpenAI, input_text:str) -> str:
        """Generate a response for the input text using the Azure Chat OpenAI model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response from the Azure Chat OpenAI model.

        """
        return self.predict(input_text)

    def test_connection(self:DzAzureChatOpenAI) -> bool:
        """Test the connection to the Azure Chat OpenAI model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is aws?"))





