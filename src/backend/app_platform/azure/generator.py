"""A class for interacting with the Azure Chat OpenAI model."""
from __future__ import annotations

#from langchain_community.chat_models.azure_openai import AzureChatOpenAI
from langchain_openai import AzureChatOpenAI 
from src.backend.core.generator import AbstractGenrator
from src.backend.core.mixin_text_connection import MixinTestConnection
from tenacity import retry, stop_after_attempt, wait_random_exponential
import base64
import httpx
from sqlmodel import Session
from langchain_core.messages import HumanMessage
from pydantic.v1 import PrivateAttr
from openai import BadRequestError
from pathlib import Path
from typing import ClassVar
from src.backend.license_manager.billing_spike_guard import billing_spike_guard
from langchain_openai import ChatOpenAI
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class DzAzureChatOpenAI(AbstractGenrator, MixinTestConnection, AzureChatOpenAI):
    """A class for interacting with the Azure Chat OpenAI model.

    This class handles generating responses for text as well as for image-based inputs,
    with support for JSON mode responses when required.
    """
    _text_db: any = PrivateAttr(default=None)
    user_name: ClassVar[str] = None
    _usecase: str = PrivateAttr(default=None)
    _username:any = PrivateAttr(default=None)

    def __init__(self: DzAzureChatOpenAI, config: dict, usecase,text_db=None,username=None) -> None:

        platform_name:str  = str(config["PLATFORM"])
        # azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
        azure_endpoint = str(config["GENERATOR"]["API_BASE"])
        azure_key = str(config[platform_name][usecase])
        # azure_key:str = str(config[platform_name]["AZURE_GENERATOR_KEY"])
        # azure_deployment:str = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
        azure_deployment = str(config["GENERATOR"]["MODEL"])
        openai_api_version:str = str(config["GENERATOR"]["OPENAI_API_VERSION"])
        temperature:float = float(config["GENERATOR"]["TEMPERATURE"])
        max_tokens:int = int(config["GENERATOR"]["MAX_TOKENS"])
        # super().__init__(
        #     azure_endpoint=azure_endpoint,
        #     openai_api_key=azure_key,
        #     azure_deployment=azure_deployment,
        #     api_version=openai_api_version,
        #     temperature=temperature,
        #     max_tokens=max_tokens,
        #     # model_kwargs={
        #     #     "chunk_size": chunk_size
        #     # }
        # )
        
        if usecase is None:
            raise ValueError("Usecase must be provided for ChatOpenAI initialization.")
        
        super().__init__(
            api_key=azure_key,  
            azure_endpoint=azure_endpoint,
            azure_deployment=azure_deployment,
            api_version=openai_api_version,
            temperature=temperature,
            max_tokens=max_tokens
        )
        self._text_db = text_db
        self._usecase = usecase
        self._username=username



    @classmethod
    def set_user_name(cls, user_name):
        cls.user_name = user_name
        logger.bind(phase="application").info(f"User name set to: {cls.user_name}")
        
    @classmethod
    def get_user_name(cls):
        return cls.user_name
        
    def _invoke(self, data, response_format):
        """Helper method to decide which invocation mode to use."""
        if response_format is not None:
            json_llm = self.bind(response_format={"type": "json_object"})
            return json_llm.invoke(data)
        else:
            return self.invoke(data)

    def _log_tokens(self, response,username,usecase):
        """Helper method to log token usage if database is available."""
        if self.__class__.user_name is None:
            raise ValueError("User name must be set before logging tokens.")
        if self._text_db is not None:
            token_usage = response.response_metadata.get('token_usage', {})
            doc_row = dict(
                input=token_usage.get('prompt_tokens', 0),
                output=token_usage.get('completion_tokens', 0),
                user_name=self.__class__.user_name,
                func_name=usecase
            )
            doctoken = self._text_db.DocToken(**doc_row)
            with Session(self._text_db.engine) as session:
                session.add(doctoken)
                session.commit()
        else:
            logger.bind(phase="application").warning("Token logging skipped: No database connection found.")
    
    @billing_spike_guard
    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(10))
    def generate_response(
        self: DzAzureChatOpenAI,
        input_text: str,
        input_image_url: str = None,
        input_image_data=None,
        response_format=None,
    ) -> str:
        """Generate a response for the input text (and optionally images) using the Azure Chat OpenAI model.

        Args:
            input_text (str): The text prompt.
            input_image_url (str, optional): URL for an image. Defaults to None.
            input_image_data (optional): Base64 image data. Defaults to None.
            response_format (optional): If set, triggers JSON response mode.

        Returns:
            str: The generated response content.
        """
        try:
            if input_text is None:
                raise ValueError("Input text cannot be None; please provide a valid string input.")

            # Error if both image URL and image data are provided.
            if input_image_url is not None and input_image_data is not None:
                print("You can either specify input_image_data or input_image_url, but not both.", flush=True)
                return None

            # Text-only branch.
            if input_image_url is None and input_image_data is None:
                response = self._invoke(input_text, response_format)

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
                response = self._invoke([message], response_format)

            # Image Data branch (assuming data is already in base64).
            elif input_image_data is not None:
                message = HumanMessage(content=[
                    {"type": "text", "text": input_text},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
                ])
                response = self._invoke([message], response_format)

            # Log the token usage.
            self._log_tokens(response)
            return response.content

        except BadRequestError:
            return None

    def test_connection(self: DzAzureChatOpenAI) -> bool:
        """Test the connection to the Azure Chat OpenAI model."""
        try:
            result = self.invoke("What is azure?")
            return bool(result)
        except Exception as e:
            logger.bind(phase="application").error(f"Connection test failed: {e}")
            return False



class DzChatOpenAI(AbstractGenrator, MixinTestConnection, ChatOpenAI):
    """A class for interacting with the OpenAI Chat model."""

    user_name: ClassVar[str] = None
    _text_db: any = PrivateAttr(default=None)
    _usecase: str = PrivateAttr(default=None)
    _username:any = PrivateAttr(default=None)

    def __init__(self:DzChatOpenAI, config: dict, usecase, text_db=None, username=None) -> None:
        if usecase is None:
            raise ValueError("Usecase must be provided for ChatOpenAI initialization.")
        
        print("usecase in generator ", usecase, flush=True)


        platform_name = str(config["PLATFORM"])
        api_key = str(config[platform_name][usecase])
        gen_section = config["GENERATOR"]
        temperature = gen_section.get("TEMPERATURE")
        max_tokens = gen_section.get("MAX_TOKENS")
        base_url = gen_section.get("API_BASE")
        model_name = gen_section.get("MODEL")

        print(platform_name, api_key, temperature, max_tokens, base_url, model_name, flush=True)

        super().__init__(
            openai_api_key=api_key,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
        )
        self._text_db = text_db
        self._usecase = usecase
        self._username=username

    @classmethod
    def set_user_name(cls, user_name):
        cls.user_name = user_name
        print(f"User name set to: {cls.user_name}")

    @classmethod
    def get_user_name(cls):
        return cls.user_name

    def _invoke(self, data, response_format):
        """Helper method to decide which invocation mode to use."""
        if response_format is not None:
            json_llm = self.bind(response_format={"type": "json_object"})
            return json_llm.invoke(data)
        else:
            return self.invoke(data)

    def _log_tokens(self, response, username, usecase):
        """Helper method to log token usage if database is available."""
        if self.__class__.user_name is None:
            raise ValueError("User name must be set before logging tokens.")
        if self._text_db is not None:
            token_usage = response.response_metadata.get('token_usage', {})
            doc_row = dict(
                input=token_usage.get('prompt_tokens', 0),
                output=token_usage.get('completion_tokens', 0),
                user_name=self.__class__.user_name,
                func_name=usecase
            )
            doctoken = self._text_db.DocToken(**doc_row)
            with Session(self._text_db.engine) as session:
                session.add(doctoken)
                session.commit()
        else:
            logger.bind(phase="application").warning("Token logging skipped: No database connection found.")

    @billing_spike_guard
    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(10))
    def generate_response(
        self:DzChatOpenAI,
        input_text: str = "",
        messages: list = None,
        model_name: str = None,
        input_image_url: str = None,
        input_image_data=None,
        response_format=None,
    ) -> str:
        """
        Generate a response using the specified model.
        """

        print("This instance was initialized for usecase:", self._usecase, flush=True)

        if input_text is None:
            raise ValueError("Input text cannot be None; please provide a valid string input.")

        # Text-only branch.
        if input_image_url is None and input_image_data is None:
            response = self._invoke(input_text, response_format)
            self._log_tokens(response, self._username, self._usecase)
            return response.content

        # Image URL branch.
        if input_image_url is not None:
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
            response = self._invoke([message], response_format)
            self._log_tokens(response, self._username, self._usecase)
            return response.content

        # Image Data branch (assuming data is already in base64).
        if input_image_data is not None:
            message = HumanMessage(content=[
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
            ])
            response = self._invoke([message], response_format)
            self._log_tokens(response, self._username, self._usecase)
            return response.content

        return None

    def test_connection(self:DzChatOpenAI) -> bool:
        """Test the connection to the OpenAI Chat model."""
        logger.bind(phase="application").info("============= connected to DzChatOpenAI ==============")
        try:
            result = self.invoke("What is aws?")
            logger.bind(phase="application").info(result)
            return bool(result)
        except Exception as e:
            logger.bind(phase="application").error(f"Connection test failed: {e}")
            return False
