"""A class for interacting with the OpenAI Chat model."""

from __future__ import annotations
from src.backend.core.generator import Generator
from langchain_community.chat_models import ChatOpenAI
from src.backend.core.mixin_text_connection import MixinTestConnection
from typing import Optional
from src.backend.core.subscription_handler import SubscriptionHandler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class DzChatOpenAI(Generator, MixinTestConnection, ChatOpenAI):
    """A class for interacting with the OpenAI Chat model.

    This class inherits from Generator for general generator functionality,
    MixinTestConnection for testing connection to the model, and ChatOpenAI for
    interfacing with the OpenAI Chat model.

    Args:
    ----
        config (dict): A dictionary containing configuration parameters including
            'PLATFORM', 'OPENAI_API_KEY', 'GENERATOR', 'MODEL_NAME', 'TEMPERATURE',
            and 'MAX_TOKENS' necessary for initializing the ChatOpenAI instance.
        subscription_handler: Optional; subscription handler for token logging.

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
        """Initialize the DzChatOpenAI instance with the provided configuration.
        
        Args:
        ----
            config (dict): Configuration dictionary containing all necessary parameters
            subscription_handler: Optional; subscription handler for token logging
        """
        # Initialize the abstract generator first
        Generator.__init__(
            self, 
            config, 
            subscription_handler
        )
        self._set_model()

    def _configure_fallback_provider(self, feature: str) -> None:
        """Configure the fallback provider settings.
        
        Args:
        ----
            feature (str): Feature name to configure fallback for
        """
        pass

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

    def _set_model(self, feature: str = None) -> None:
        """Set the model name for the OpenAI generator.
        
        This method reinitializes the ChatOpenAI instance with the new model
        while preserving other configuration and instance variables.
        
        Args:
        ----
            model_name (str): Name of the model to use
        """
        if feature is None:
            feature = "MODEL_NAME"
            print("No model name provided; defaulting to :", self._config["GENERATOR"][feature])
        logger.bind(phase="on_premise_generator").info(f" using model {feature}")
        # Save current state
        subscription_handler = self._subscription_handler  # Save subscription handler
        model_id = self._config["GENERATOR"][feature]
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
        self._subscription_handler = subscription_handler  # Restore subscription handler
