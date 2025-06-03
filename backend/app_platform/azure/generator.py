"""A class for interacting with the Azure Chat OpenAI model."""
from __future__ import annotations

from langchain_community.chat_models.azure_openai import AzureChatOpenAI
from langchain_community.chat_models import ChatOpenAI

from backend.core.generator import AbstractGenrator, BaseDzChatModel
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
import inspect
from backend.utils.tracer import trace
import yaml
from pathlib import Path


# from backend.license_manager.billing_spike_guard import BillingSpikeGuard
from backend.license_manager.billing_spike_guard import BillingSpikeGuard, BillingSpikeException
# Instantiate the decorator with your desired limit
billing_guard = BillingSpikeGuard()
# print(f"[INIT] Billing guard created with limit = {billing_guard}", flush=True)
class DzAzureChatOpenAI(BaseDzChatModel, AzureChatOpenAI):
    """
    Azure-specific DzChat implementation.
    """
    _text_db: any = PrivateAttr(default=None)
    def __init__(self, config: dict, text_db=None, username=None) -> None:
        print("config: ", config, flush=True)
        platform_name = str(config["PLATFORM"])
        azure_endpoint = str(config["GENERATOR"]["AZURE_ENDPOINT"])
        azure_key = str(config[platform_name]["AZURE_GENERATOR_KEY"])
        azure_deployment = str(config["GENERATOR"]["AZURE_DEPLOYMENT"])
        openai_api_version = str(config["GENERATOR"]["OPENAI_API_VERSION"])
        temperature = float(config["GENERATOR"]["TEMPERATURE"])
        max_tokens = int(config["GENERATOR"]["MAX_TOKENS"])
        # This line handles both AzureChatOpenAI and BaseDzChatModel
        # super().__init__(
        #     text_db=text_db,
        #     azure_endpoint=azure_endpoint,
        #     api_key=azure_key,
        #     azure_deployment=azure_deployment,
        #     openai_api_version=openai_api_version,
        #     temperature=temperature,
        #     max_tokens=max_tokens,
        # )

        BaseDzChatModel.__init__(self, text_db)
        AzureChatOpenAI.__init__(self,  
            azure_endpoint=azure_endpoint,
            api_key=azure_key,
            azure_deployment=azure_deployment,
            openai_api_version=openai_api_version,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        # self._text_db = text_db

class DzChatOpenAI(BaseDzChatModel, ChatOpenAI):
    """
    OpenAI-specific DzChat implementation.
    """
    _text_db: any = PrivateAttr(default=None)
    def __init__(self, config: dict, text_db=None, username=None) -> None:
        print("config: ", config, flush=True)
        gen_section = config["GENERATOR"]
        api_key = gen_section.get("API_KEY")
        temperature = gen_section.get("TEMPERATURE")
        max_tokens = gen_section.get("MAX_TOKENS")
        base_url = gen_section.get("API_BASE")
        model_name = gen_section.get("MODEL")
        # This line handles both ChatOpenAI and BaseDzChatModel
        BaseDzChatModel.__init__(self, text_db)
        ChatOpenAI.__init__(self,
            openai_api_key=api_key,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            base_url=base_url,
        )
        self._text_db = text_db
