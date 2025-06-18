"""A class for interacting with the OpenAI Chat model."""

from __future__ import annotations
import asyncio
from itertools import islice
from backend.core.generator import AbstractGenrator
from langchain_community.chat_models import ChatOpenAI
from pathlib import Path
import base64
from sqlmodel import Session
import httpx
from langchain_core.messages import HumanMessage
from backend.core.mixin_text_connection import MixinTestConnection
from typing import List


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

    def __init__( self: DzChatOpenAI, config: dict, text_db = None,user_db = None,subscription_id=None, subscription_plan_id = None) -> None:
        """Initializes the DzChatOpenAI instance with the provided configuration.
        Args:
        ----
            config (dict): A dictionary containing configuration parameters including
                'PLATFORM', 'OPENAI_API_KEY', 'GENERATOR', 'MODEL_NAME', 'TEMPERATURE',
                and 'MAX_TOKENS' necessary for initializing the ChatOpenAI instance.
            text_db: Optional; database connection for logging token usage.
            user_db: Optional; database connection for user information.
            subscription_id: Optional; ID of the user's subscription.
            subscription_plan_id: Optional; ID of the user's subscription plan.

        """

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
    def __model_setter(self, model_name):
        # print(self._config["GENERATOR"]["TEMPERATURE"])
        # platform_name= self._config["PLATFORM"]
        # Save the current values
        text_db = self._text_db
        user_db = self._user_db
        subscription_id = self._subscription_id
        subscription_plan_id = self._subscription_plan_id
        super().__init__(
            openai_api_key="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",#self._config[platform_name]["OPENAI_API_KEY"],
            model_name=model_name,
            temperature=0.01,#self._config["GENERATOR"]["TEMPERATURE"],
            max_tokens=4096,#self._config["GENERATOR"]["MAX_TOKENS"],
            base_url="http://localhost:4000"#self._config["GENERATOR"]["BASE_URL"],
        )
        # Restore the saved values
        self._text_db = text_db
        self._user_db = user_db
        self._subscription_id = subscription_id
        self._subscription_plan_id = subscription_plan_id
    def generate_response(
        self: DzChatOpenAI, input_text: str = "", messages: list = [], model_name=None,  input_image_url: str = None,
        input_image_data=None, response_format=None, batched = False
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
        elif model_name == "regllm_checklist_runpod":
            self.__model_setter(model_name = "regllm_checklist_runpod")
        elif model_name == "regllm_steps_runpod":
            self.__model_setter(model_name = "regllm_steps_runpod")
        elif model_name == "regllm_span_runpod":
            self.__model_setter(model_name = "regllm_span_runpod")
        else:
            self.__model_setter(model_name="phi_base_model")
        
        # if isinstance(messages, list) and len(messages) != 0:
        #     res = self.invoke(messages)
        # elif isinstance(input_text, str) and len(input_text) != 0:
        #     res = self.invoke(input_text)
        # else:
        #     raise NotImplementedError("You should pass either messages or input_text")
        
        # print("model response",res, flush=True)
        if batched:
            if isinstance(input_text, str):
                raise ValueError("Input text should be a list of strings for batched inference")
            return asyncio.run(self.generate_concurrent_responses(input_texts = input_text))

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
    async def generate_concurrent_responses(self, input_texts: List[str]):
        tasks = []
        for text in input_texts:
            task = self.ainvoke(text)
            tasks.append(task)
        responses = await asyncio.gather(*tasks)
        [self._log_tokens(response) for response in responses]
        return [response.content for response in responses]

    async def batched_generation(self, input_texts: List[str], batch_size=6, delay=0.1):
        def chunked(iterable, size):
            iterator = iter(iterable)
            while chunk := list(islice(iterator, size)):
                yield chunk
        all_responses = []
        for batch in chunked(input_texts, batch_size):
            if len(all_responses) > 0:
                await asyncio.sleep(delay)
            batch_responses = await self.generate_concurrent_responses(batch)
            all_responses.extend(batch_responses)
        return all_responses
    def test_connection(self: DzChatOpenAI) -> bool:
        """Test the connection to the OpenAI Chat model.

        Returns
        -------
            bool: True if connection succeeded, False otherwise.

        """
        return bool(self.generate_response(input_text = "What is openai?"))
