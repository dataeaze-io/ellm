"""A class for interacting with the Azure Chat OpenAI model."""

from __future__ import annotations
# from langchain_openai import AzureChatOpenAI 
from langchain_community.chat_models import ChatOpenAI
from src.backend.core.generator import AbstractGenrator
from src.backend.core.mixin_text_connection import MixinTestConnection
from tenacity import retry, stop_after_attempt, wait_random_exponential
from pydantic.v1 import PrivateAttr
from typing import Any, Optional
from openai import BadRequestError


class DzAzureChatOpenAI(AbstractGenrator, MixinTestConnection, ChatOpenAI):
    """A class for interacting with the Azure Chat OpenAI model.

    This class handles generating responses for text as well as for image-based inputs,
    with support for JSON mode responses when required.

    Args:
    ----
        config (dict): Configuration dictionary containing Azure-specific parameters
        text_db: Optional; database connection for logging token usage
        user_db: Optional; database connection for user information
        subscription_id: Optional; ID of the user's subscription
        subscription_plan_id: Optional; ID of the user's subscription plan

    Attributes:
    ----------
        All attributes are inherited from parent classes.

    Methods:
    -------
        All common methods are now inherited from AbstractGenrator.
        Only platform-specific implementations are defined here.
    """
    
    _text_db: Optional[Any] = PrivateAttr(default=None)

    def __init__(
        self, 
        config: dict, 
        text_db=None, 
        user_db=None, 
        subscription_id=None, 
        subscription_plan_id=None
    ) -> None:
        """Initialize the DzAzureChatOpenAI instance with the provided configuration.
        
        Args:
        ----
            config (dict): Configuration dictionary containing all necessary Azure parameters
            text_db: Optional; database connection for logging token usage
            user_db: Optional; database connection for user information
            subscription_id: Optional; ID of the user's subscription
            subscription_plan_id: Optional; ID of the user's subscription plan
        """
        # Initialize the abstract generator first (this calls _initialize_platform_client)
        AbstractGenrator.__init__(
            self, 
            config, 
            text_db, 
            user_db, 
            subscription_id, 
            subscription_plan_id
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
            return json_llm.invoke(data)
        else:
            return self.invoke(data)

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


    def _set_model(self, model_name: str = None) -> None:
        """Set the model name for the OpenAI generator.
        
        This method reinitializes the ChatOpenAI instance with the new model
        while preserving other configuration and instance variables.
        
        Args:
        ----
            model_name (str): Name of the model to use
        """
        if model_name is None:
            model_name = "MODEL_NAME"
            print("No model name provided defaulting ", self._config["GENERATOR"][model_name])
            
        db = self._text_db
        model_id = self._config["GENERATOR"][model_name]
        openai_api_key = self._config["AZURE"]["GENERATOR"]
        temperature = self._config["GENERATOR"]["TEMPERATURE"]
        max_tokens = self._config["GENERATOR"]["MAX_TOKENS"]
        base_url = self._config["GENERATOR"]["BASE_URL"]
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
        self._text_db = db
        

    def test_connection(self) -> bool:
        """Test the connection to the Azure Chat OpenAI model.

        Returns:
        -------
            bool: True if connection succeeded, False otherwise
        """
        try:
            result = self.generate_response("What is AWS?")
            return bool(result)
        except Exception as e:
            print(f"Azure connection test failed: {str(e)}", flush=True)
            return False
