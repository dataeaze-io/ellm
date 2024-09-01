"""A class for interacting with the Azure Chat OpenAI model."""
from __future__ import annotations

from langchain_community.chat_models.azure_openai import AzureChatOpenAI

from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection
from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
)


from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
) 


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

        platform_name:str  = str(config["PLATFORM"])

        azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
        azure_key:str = str(config[platform_name]["AZURE_KEY"])

        azure_deployment:str = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
        openai_api_version:str = str(config["GENERATOR"]["OPENAI_API_VERSION"])
        temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
        max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])


        super().__init__(azure_endpoint = azure_endpoint,
                         api_key=azure_key,
                         azure_deployment = azure_deployment,
                         openai_api_version=openai_api_version,
                         temperature=temperature,
                         max_tokens=max_tokens)

    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(100))
    def generate_response(self:DzAzureChatOpenAI, input_text:str) -> str:
        """Generate a response for the input text using the Azure Chat OpenAI model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response from the Azure Chat OpenAI model.

        """
        return self.invoke(input_text).content

    def test_connection(self:DzAzureChatOpenAI) -> bool:
        """Test the connection to the Azure Chat OpenAI model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is aws?"))





