"""A class for interacting with the OpenAI Chat model."""

from __future__ import annotations
from src.backend.core.generator import AbstractGenrator
from langchain_community.chat_models import ChatOpenAI
from src.backend.core.mixin_text_connection import MixinTestConnection
from pydantic.v1 import PrivateAttr
from typing import Any, Optional


class DzChatOpenAI(AbstractGenrator, MixinTestConnection, ChatOpenAI):
    """A class for interacting with the OpenAI Chat model.

    This class inherits from AbstractGenrator for general generator functionality,
    MixinTestConnection for testing connection to the model, and ChatOpenAI for
    interfacing with the OpenAI Chat model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'OPENAI_API_KEY', 'GENERATOR', 'MODEL_NAME', 'TEMPERATURE',
            and 'MAX_TOKENS' necessary for initializing the ChatOpenAI instance.
        text_db: Optional; database connection for logging token usage.
        user_db: Optional; database connection for user information.
        subscription_id: Optional; ID of the user's subscription.
        subscription_plan_id: Optional; ID of the user's subscription plan.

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
        """Initialize the DzChatOpenAI instance with the provided configuration.
        
        Args:
        ----
            config (dict): Configuration dictionary containing all necessary parameters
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
        self._set_model()

    def _invoke_model(self, data, response_format=None):
        """OpenAI-specific model invocation.
        
        Args:
        ----
            data: The processed input data (text or HumanMessage)
            response_format: Optional response format specification
            
        Returns:
        -------
            The response object from the OpenAI model
        """
        return self.invoke(data)

    async def _async_invoke(self, text: str):
        """Async OpenAI model invocation for concurrent processing.
        
        Args:
        ----
            text (str): Input text for generation
            
        Returns:
        -------
            The response object from the OpenAI model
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
            print("No model name provided; defaulting to :", self._config["GENERATOR"][model_name])
        db = self._text_db
        model_id = self._config["GENERATOR"][model_name]
        openai_api_key = self._config["ON_PREMISE"]["GENERATOR"]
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
        """Test the connection to the OpenAI Chat model.

        Returns:
        -------
            bool: True if connection succeeded, False otherwise
        """
        try:
            result = self.generate_response("what is openai")
            return bool(result)
        except Exception as e:
            print(f"OpenAI connection test failed: {str(e)}", flush=True)
            return False
