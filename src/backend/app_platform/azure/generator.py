"""A class for interacting with the Azure Chat OpenAI model."""

from __future__ import annotations
# from langchain_openai import AzureChatOpenAI 
from langchain_community.chat_models import ChatOpenAI
from src.backend.core.generator import Generator
from src.backend.core.mixin_text_connection import MixinTestConnection
from typing import Optional
from src.backend.core.subscription_handler import SubscriptionHandler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from langchain_core.messages import HumanMessage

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
        )# Initialize fallback client as None - will be configured when needed
        self._fallback_client = None
        self._primary_feature = None
        self._fallback_feature = None
        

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
        if isinstance(data, HumanMessage):
            data = [data]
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
        return response

    def _invoke_fallback_model(self, data, response_format=None):
            """Cerebras fallback model invocation via OpenRouter.
            
            Args:
            ----
                data: The processed input data (text or HumanMessage)
                response_format: Optional response format specification
                
            Returns:
            -------
                The response object from the Cerebras model
            """
            if self._fallback_client is None:
                raise RuntimeError("Fallback client not configured. Call _configure_fallback_provider first.")
            
            if isinstance(data, HumanMessage):
                data = [data]
                
            service_type = self._config.get("FALLBACK", {}).get("SERVICE_PROVIDER", "openrouter")            
            provider_name = self._config.get("CEREBRAS", {}).get("PROVIDER", "cerebras")
            
            logger.bind(phase="data_ingestion").info(f"Invoking {provider_name} fallback model via {service_type}.")
            
            if response_format is not None:
                json_llm = self._fallback_client.bind(response_format={"type": "json_object"})
                response = json_llm.invoke(data)
            else:
                response = self._fallback_client.invoke(data)
            return response
        
    def _configure_fallback_provider(self, feature: str = None) -> None:
        """Configure the Cerebras fallback provider settings.
        
        Args:
        ----
            feature (str): Feature name to configure fallback for
        """
        if feature is None:
            feature = self._config["DEFAULT"]["MODEL_NAME"]
            
        self._primary_feature = feature
        self._set_model(feature)
        # Set fallback feature - you can customize this logic
        # For now, assuming there's a CEREBRAS section in config
        fallback_feature = "FALLBACK"  # or derive from config
        self._fallback_feature = fallback_feature
        
        try:
            # Configure Cerebras fallback client
            if fallback_feature in self._config:
                fallback_config = self._config[fallback_feature]
                
                model_id = fallback_config["MODEL_NAME"]
                temperature = fallback_config.get("TEMPERATURE", 0.7)
                max_tokens = fallback_config.get("MAX_TOKENS", 4000)
                base_url = fallback_config["BASE_URL"]
                
                # Get API key - try multiple possible locations
                openai_api_key = None
                if "AZURE" in self._config and fallback_feature in self._config["AZURE"]:
                    openai_api_key = self._config["AZURE"][fallback_feature]
                    
                # if "CEREBRAS" in self._config and "API_KEY" in self._config["CEREBRAS"]:
                    # openai_api_key = self._config["CEREBRAS"]["API_KEY"]
                # elif "OPENROUTER_API_KEY" in self._config:
                    # openai_api_key = self._config["OPENROUTER_API_KEY"]
                else:
                    raise ValueError("No API key found for Cerebras fallback provider")
                
                # Configure model kwargs based on service type and provider
                model_kwargs = {}
                service_type = fallback_config.get("SERVICE", "openrouter")
                
                if service_type.lower() == "openrouter":
                    provider_name = fallback_config.get("PROVIDER")
                    enable_thinking = fallback_config.get("ENABLE_THINKING", False)
                    separate_reasoning = fallback_config.get("SEPARATE_REASONING", True)
                    reasoning = self._config[feature].get("REASONING", "high")

                    if provider_name:
                        model_kwargs["extra_body"] = {
                            "provider": {"order": [provider_name]},
                            "chat_template_kwargs": {"enable_thinking": enable_thinking},
                            "separate_reasoning": separate_reasoning,
                            "reasoning": reasoning
                        }
                        # logger.bind(phase="generator_logs").info(f"Configuring OpenRouter with provider: {provider_name}")
                
                self._fallback_client = ChatOpenAI(
                    openai_api_key=openai_api_key,
                    model_name=model_id,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    base_url=base_url,
                    model_kwargs=model_kwargs
                )
                
                # logger.bind(phase="generator_logs").info(f"Configured Cerebras fallback provider: {model_id} via {service_type}")
                
            else:
                logger.bind(phase="generator_logs").warning(f"Fallback feature '{fallback_feature}' not found in config")
                
        except Exception as e:
            logger.bind(phase="generator_logs").error(f"Failed to configure fallback provider: {str(e)}")
            self._fallback_client = None
            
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
        fallback_timeout = self._fallback_timeout 
        current_provider = self._current_provider
        fallback_provider = self._fallback_provider
        fallback_client = self._fallback_client
        primary_feature = self._primary_feature
        fallback_feature = self._fallback_feature
        
        model_id = self._config[feature]["MODEL_NAME"]
        openai_api_key = self._config["AZURE"][feature]
        temperature = self._config[feature]["TEMPERATURE"]
        max_tokens = self._config[feature]["MAX_TOKENS"]
        base_url = self._config[feature]["BASE_URL"]
        config = self._config
        model_kwargs = {}

        service_type = self._config[feature]["SERVICE_PROVIDER"]  # "azure" or "openrouter"
        if service_type.lower() == "openrouter":
            provider_name = self._config[feature].get("PROVIDER")  
            enable_thinking = self._config[feature].get("ENABLE_THINKING", False)
            separate_reasoning = self._config[feature].get("SEPARATE_REASONING", True)
            reasoning = self._config[feature].get("REASONING", "high")
            model_kwargs["extra_body"] = {
                "provider": {"only": [provider_name]},
                "chat_template_kwargs": {"enable_thinking": enable_thinking},  # Enable reasoning steps
                "separate_reasoning": separate_reasoning, # Return reasoning steps separately
                "reasoning_effort": reasoning
            }
        # Reinitialize ChatOpenAI with new model
        ChatOpenAI.__init__(
            self,
            openai_api_key=openai_api_key,
            model_name=model_id,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
            model_kwargs=model_kwargs
        )
        
        # Restore the saved values
        self.model_name = model_id
        self._config = config
        self._subscription_handler = subscription_handler
        self._fallback_timeout = fallback_timeout
        self._current_provider = current_provider
        self._fallback_provider = fallback_provider
        self._fallback_client = fallback_client
        self._primary_feature = primary_feature
        self._fallback_feature = fallback_feature
