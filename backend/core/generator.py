"""An abstract base class defining the interface for response generation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from backend.core.mixin_text_connection import MixinTestConnection
from sqlmodel import Session
from langchain_core.messages import HumanMessage
from pathlib import Path
import base64
from pydantic.v1 import PrivateAttr
import httpx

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

class BaseDzChatModel(AbstractGenrator, MixinTestConnection):
    _text_db: any = PrivateAttr(default=None)
    def __init__(self, text_db=None):
            self._text_db = text_db
            # super().__init__(**kwargs)

    def _invoke(self, data, response_format):
        if response_format is not None:
            json_llm = self.bind(response_format={"type": "json_object"})
            return json_llm.invoke(data)
        else:
            print(data)
            return self.invoke(data)

    def _log_tokens(self, response):
        if self._text_db is not None:
            token_usage = response.response_metadata.get('token_usage', {})
            doc_row = dict(
                input=token_usage.get('prompt_tokens', 0),
                output=token_usage.get('completion_tokens', 0),
            )
            print("tokens consumed: ", flush=True)
            print(doc_row, flush=True)
            doctoken = self._text_db.DocToken(**doc_row)
            with Session(self._text_db.engine) as session:
                session.add(doctoken)
                session.commit()

    def generate_response(
        self,
        input_text: str = "",
        messages: list = None,
        model_name: str = None,
        input_image_url: str = None,
        input_image_data=None,
        response_format=None,
    ) -> str:
        if input_text is None:
            raise ValueError("Input text cannot be None; please provide a valid string input.")

        # Text only
        if input_image_url is None and input_image_data is None:
            print("input_text: ", input_text, flush=True)
            response = self._invoke(input_text, response_format)
            print("====================== ", flush=True)
            print(response, flush=True)
            print(response.response_metadata, flush=True)
            self._log_tokens(response)
            return response.content

        # Image from URL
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
            self._log_tokens(response)
            return response.content

        # Image from provided base64 data
        if input_image_data is not None:
            message = HumanMessage(content=[
                {"type": "text", "text": input_text},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{input_image_data}"}},
            ])
            response = self._invoke([message], response_format)
            print("====================== ", flush=True)
            print(response, flush=True)
            print(response.response_metadata, flush=True)
            self._log_tokens(response)
            return response.content

        return None

    def test_connection(self) -> bool:
        print("===========================", flush=True)
        try:
            result = self.invoke("What is aws?")
            print(result)
            return bool(result)
        except Exception as e:
            print(f"Connection test failed: {e}", flush=True)
            return False
