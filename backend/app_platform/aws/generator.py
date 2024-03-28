"""A class for interacting with the Bedrock Chat model for generating responses."""
from __future__ import annotations

import logging

import boto3
from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection
from langchain_community.chat_models import BedrockChat
import botocore.exceptions

logging.basicConfig(level=logging.INFO)


class DzBedrockChat(AbstractGenrator,MixinTestConnection,BedrockChat):
    """A class for interacting with the Bedrock Chat model for generating responses.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and BedrockChat for
    interfacing with the Bedrock Chat model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'GENERATOR', 'ACCESS_KEY', 'ACCESS_ID', 'REGION_NAME',
            'MODEL_ID', 'TEMPERATURE', and 'MAX_TOKENS' necessary for initializing
            the BedrockChat instance.

    Attributes:
    ----------
        None

    Methods:
    -------
        __init__: Initializes the DzBedrockChat instance with \
            the provided configuration.
        generate_response: Generates a response for the \
            input text using the Bedrock Chat model.
        test_connection: Tests the connection to the Bedrock Chat model.

    """

    def __init__(self:DzBedrockChat,config: dict,*args,**kwargs) -> None:

        try:
            platform_name:str = str(config["PLATFORM"])
            __aws_secret_access_key:str = str(config[platform_name]["ACCESS_KEY"])

            __aws_access_key_id:str = str(config[platform_name]["ACCESS_ID"])
            region_name:str = str(config["GENERATOR"]["REGION_NAME"])

            model_id:str = str(config["GENERATOR"]["MODEL_ID"])
            temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
            max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])

            # Create a boto3 client for the Bedrock Runtime service
            bedrock_client = boto3.client(
                service_name="bedrock-runtime",
                aws_access_key_id=__aws_access_key_id,
                aws_secret_access_key=__aws_secret_access_key,
                region_name=region_name,
            )

            # For claude v3 the max token parameter name is "max_tokens" \
                # for claude v2 use "max_tokens_to_sample"
            model_kwargs = {"temperature":temperature,"max_tokens":max_tokens}
            super().__init__(model_id=model_id,client=bedrock_client,\
                model_kwargs=model_kwargs)
        except KeyError as e:
            logging.error(f"Missing configuration key: {str(e)}")
        except botocore.exceptions.InvalidRegionError as e:
        # Handle invalid region error
            raise ValueError(f"Invalid region provided in the configuration: {e}")

    def generate_response(self:DzBedrockChat, input_text:str) -> str:
        """Generate a response for the input text using the Bedrock Chat model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response from the Bedrock Chat model.

        """
        try:
            return self.invoke(input_text).content
        except Exception as e:
            logging.error(f"Error generating response: {str(e)}")
            raise

    def test_connection(self:DzBedrockChat) -> bool:
        """Test the connection to the Bedrock Chat model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        try:
            return bool(self.invoke("What is aws?"))
        except Exception as e:
            logging.error(f"Connection test failed: {str(e)}")
            return False
