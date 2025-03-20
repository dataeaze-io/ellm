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
import base64
import httpx
from sqlmodel import Session

from langchain_core.messages import HumanMessage

from pydantic.v1 import PrivateAttr
from openai import BadRequestError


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

    _text_db: any = PrivateAttr(default=None)

    def __init__(self:DzAzureChatOpenAI,config: dict, text_db=None) -> None:

        platform_name:str  = str(config["PLATFORM"])

        azure_endpoint:str = str(config["GENERATOR"]["AZURE_ENDPOINT"])
        azure_key:str = str(config[platform_name]["AZURE_GENERATOR_KEY"])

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
        
        self._text_db=text_db

    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(10))
    def generate_response(self:DzAzureChatOpenAI, input_text:str, 
                          input_image_url:str=None, input_image_data=None) -> str:
        """Generate a response for the input text using the Azure Chat OpenAI model.

        Args:
        ----
            input_text (str): The input text for which response needs to be generated.
            input_image_url (str): The input image url for which response needs to be generated.
            input_image_data (str): The input image data for which response needs to be generated

        Returns:
        -------
            str: The generated response from the Azure Chat OpenAI model.

        
        """
        try:
            if input_text is None:
                raise ValueError("Input text can not be None, Provide a valid s string input")
            elif input_image_url is None and input_image_data is None: 
                response = self.invoke(input_text)
                
                if self._text_db is not None:
                    doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
                        output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0))
                    
                    doctoken = self._text_db.DocToken(**doc_row)
                    with Session(self._text_db.engine) as session:
                        session.add(doctoken)
                        session.commit()
                else:
                    print("No database connection found", flush=True)

                
                return response.content
            elif input_image_url is not None and input_image_data is None:
                image_data = base64.b64encode(httpx.get(input_image_url).content).decode("utf-8")
                message = HumanMessage(
                    content=[
                        {"type": "text", "text":input_text },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{image_data}"},
                        },
                    ]
                )

                response = self.invoke([message])
                
                if self._text_db is not None:
                    doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
                        output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0))
                    
                    doctoken = self._text_db.DocToken(**doc_row)
                    with Session(self._text_db.engine) as session:
                        session.add(doctoken)
                        session.commit()
                else:
                    print("No database connection found", flush=True)
                return response.content
            elif input_image_url is None and input_image_data is not None:
                message = HumanMessage(
                    content=[
                        {"type": "text", "text":input_text},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"},
                        },
                    ]
                )

                response = self.invoke([message])
                
                if self._text_db is not None:
                    doc_row = dict(input= response.response_metadata.get('token_usage',{}).get('prompt_tokens',0),
                        output= response.response_metadata.get('token_usage',{}).get('completion_tokens',0))
                    
                    doctoken = self._text_db.DocToken(**doc_row)
                    with Session(self._text_db.engine) as session:
                        session.add(doctoken)
                        session.commit()
                else:
                    print("No database connection found", flush=True)

                return response.content
            elif input_image_url is None and input_image_data is not None:
                print("you can either specify input_image_data or input_image_url, but not both.", flush=True)
                return None
            else:
                print("Invalid condition reached", flush=True)
                return None
        except BadRequestError:
            return None

    def test_connection(self:DzAzureChatOpenAI) -> bool:
        """Test the connection to the Azure Chat OpenAI model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.invoke("What is aws?"))