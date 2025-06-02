"""A class for interacting with the OpenAI Chat model."""

from __future__ import annotations
from flask import Flask, Response, jsonify, request, send_file, session
from backend.core.generator import AbstractGenrator
from langchain_community.chat_models import ChatOpenAI
from pydantic.v1 import PrivateAttr
from pathlib import Path
import base64
from sqlmodel import Session
import httpx
from langchain_core.messages import HumanMessage

from backend.core.mixin_text_connection import MixinTestConnection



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


    def __init__( self: DzChatOpenAI, config: dict, text_db = None) -> None:
        """Initialize the DzChatOpenAI instance with the provided configuration."""

        platform_name = config["PLATFORM"]
        open_ai_key = config[platform_name]["OPENAI_API_KEY"]
        temperature = config["GENERATOR"]["TEMPERATURE"]
        max_tokens = config["GENERATOR"]["MAX_TOKENS"]
        base_url = config["GENERATOR"]["BASE_URL"]
        model_name = config["GENERATOR"]["MODEL_NAME"]
        
        super().__init__(
            openai_api_key=open_ai_key,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
        )
        self._text_db = text_db

        
    

    def set_textdb(self: DzChatOpenAI, text_db):
        """Set the text database connection for logging token usage."""
        self._text_db = text_db
        print("text_db",self._text_db, flush=True)
    

    def __model_setter(self, model_name):
        # print(self._config["GENERATOR"]["TEMPERATURE"])
        platform_name= self._config["PLATFORM"]
        # Save the current values
        text_db = self._text_db

        super().__init__(
            openai_api_key=self._config[platform_name]["OPENAI_API_KEY"],
            model_name=model_name,
            temperature=self._config["GENERATOR"]["TEMPERATURE"],
            max_tokens=self._config["GENERATOR"]["MAX_TOKENS"],
            base_url=self._config["GENERATOR"]["BASE_URL"],
        )
        # Restore the saved values
        self._text_db = text_db


    def generate_response(
        self: DzChatOpenAI, input_text: str = "", messages: list = [], model_name=None,  input_image_url: str = None,
        input_image_data=None, response_format=None,
    ) -> str:
        """Generate a response for the input text using the OpenAI Chat model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.

        Returns:
        -------
            str: The generated response from the OpenAI Chat model.

        """
        # print(model_name, flush = True)
        if model_name is None:
            self.__model_setter(model_name="phi_base_model")
        # else: self.__model_setter(model_name=model_name)
        elif model_name == "regllm_base_model":
            self.__model_setter(model_name="regllm_base_model")
        elif model_name == "regllm_checklist_model":
            self.__model_setter(model_name="regllm_checklist_model")
        elif model_name == "regllm_audit_model":
            self.__model_setter(model_name="regllm_audit_model")
        elif model_name == "regllm_span_model":
            self.__model_setter(model_name="regllm_span_model")
        elif model_name == "phi_base_model":
            self.__model_setter(model_name="phi_base_model")
        elif model_name == "gemini_flash":
            self.__model_setter(model_name = "gemini_flash")
        elif model_name == "gemini_flash_2.5":
            self.__model_setter(model_name = "gemini_flash_2.5")
        else:
            self.__model_setter(model_name="phi_base_model")

        if input_text is None:
                raise ValueError("Input text cannot be None; please provide a valid string input.")

            # Error if both image URL and image data are provided.
        if input_image_url is not None and input_image_data is not None:
            print("You can either specify input_image_data or input_image_url, but not both.", flush=True)
            return None

        # Text-only branch.
        if input_image_url is None and input_image_data is None:
            response = self.invoke(input_text, response_format)

        # Image URL branch.
        elif input_image_url is not None:
            if isinstance(input_image_url, str):
                if Path(input_image_url).exists():
                    with open(input_image_url, "rb") as image_file:
                        encoded_image = base64.b64encode(image_file.read()).decode('utf-8')
                else:
                    image_response = httpx.get(input_image_url)
                    encoded_image = base64.b64encode(image_response.content).decode("utf-8")
            message = HumanMessage(content=[
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded_image}"}},
            ])
            response = self.invoke([message], response_format)

        # Image Data branch (assuming data is already in base64).
        elif input_image_data is not None:
            print("Checkpoint 3", flush=True)
            message = HumanMessage(content=[
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
            ])
            response = self.invoke([message], response_format)
            print("Checkpoint 4", flush=True)

        return response.content

    def test_connection(self: DzChatOpenAI) -> bool:
        """Test the connection to the OpenAI Chat model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.generate_response(input_text = "What is openai?"))
