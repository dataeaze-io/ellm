"""A class for interacting with the Azure Chat OpenAI model."""

from __future__ import annotations
# from langchain_openai import AzureChatOpenAI 
from langchain_community.chat_models import ChatOpenAI
from src.backend.core.generator import Generator
from src.backend.core.mixin_text_connection import MixinTestConnection
from tenacity import retry, stop_after_attempt, wait_random_exponential
from pydantic.v1 import PrivateAttr
from typing import Any, Optional
from openai import BadRequestError
from src.backend.core.subscription_handler import SubscriptionHandler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class DzAzureChatOpenAI(Generator, MixinTestConnection, ChatOpenAI):
    """A class for interacting with the Azure Chat OpenAI model.

    This class handles generating responses for text as well as for image-based inputs,
    with support for JSON mode responses when required.

    Args:
    ----
        config (dict): Configuration dictionary containing Azure-specific parameters
        subscription_handler: Optional; subscription handler for token logging

    Attributes:
    ----------
        All attributes are inherited from parent classes.

    Methods:
    -------
        All common methods are now inherited from Generator.
        Only platform-specific implementations are defined here.
    """

    def __init__(
        self, 
        config: dict, 
        subscription_handler: Optional[SubscriptionHandler] = None
    ) -> None:
        """Initialize the DzAzureChatOpenAI instance with the provided configuration.
        
        Args:
        ----
            config (dict): Configuration dictionary containing all necessary Azure parameters
            subscription_handler: Optional; subscription handler for token logging
        """
        # Initialize the abstract generator first
        Generator.__init__(
            self, 
            config, 
            subscription_handler
        )

    def _invoke_model(self, data, response_format=None):
        """Azure-specific model invocation with JSON mode support.
        
        Args:
        ----
            data: The processed input data (text or HumanMessage)
            response_format: Optional response format specification
            
        Returns:
        -------
            The response object from the Azure OpenAI model
        """
        if response_format is not None:
            json_llm = self.bind(response_format={"type": "json_object"})
            response = json_llm.invoke(data)
        else:
            logger.bind(phase="data_ingestion").info("Invoking Azure OpenAI model with text input.")
            response = self.invoke(data)
        # elapsed = time.time() - t_start
        # if timer_label is None:
        #     timer_label = model_name if model_name else "model"
        # print(f"Time taken for model response: {timer_label} {elapsed}", flush=True)
        print("====================== ", flush=True)
        print(response, flush=True)
        print(getattr(response, "response_metadata", {}), flush=True)
        self._log_tokens(response)
        return response


    async def _async_invoke(self, text: str):
        """Async Azure OpenAI model invocation for concurrent processing.
        
        Args:
        ----
            text (str): Input text for generation
            
        Returns:
        -------
            The response object from the Azure OpenAI model
        """
        return await self.ainvoke(text)

    def _set_model(self, feature: str = None) -> None:
        """Set the model name for the OpenAI generator.
        
        This method reinitializes the ChatOpenAI instance with the new model
        while preserving other configuration and instance variables.
        
        Args:
        ----
            model_name (str): Name of the model to use
        """
        if feature is None:
            feature =self._config["DEFAULT"]["MODEL_NAME"]
            print("No model name provided defaulting ", self._config["DEFAULT"]["MODEL_NAME"])
            
        # Save current state
        subscription_handler = self._subscription_handler  # Save subscription handler
        model_id = self._config[feature]["MODEL_NAME"]
        openai_api_key = self._config["AZURE"][feature]
        temperature = self._config[feature]["TEMPERATURE"]
        max_tokens = self._config[feature]["MAX_TOKENS"]
        base_url = self._config[feature]["BASE_URL"]
        config = self._config
        
        # Reinitialize ChatOpenAI with new model
        ChatOpenAI.__init__(
            self,
            openai_api_key=openai_api_key,
            model_name=model_id,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
        )
        
        # Restore the saved values
        self.model_name = model_id
        self._config = config
        self._subscription_handler = subscription_handler  # Restore subscription handler
