from abc import ABC, ABCMeta, abstractmethod
import os
import boto3
import torch
from langchain.llms import HuggingFaceTextGenInference
from langchain.llms import VLLMOpenAI
from langchain.chat_models import ChatOpenAI
from langchain.llms.bedrock import Bedrock
from torch import cuda, bfloat16
import transformers
# import config as cfg
# from model import get_bedrock_client
import importlib


class dz_llm(ABC):
    def get_llm(self, config=None):
        llm_type = config['MODEL_API']
        print(llm_type)
        llm_class = getattr(importlib.import_module(__name__), llm_type)
        # print(llm_class.get_llm(self))
        # Call class-specific get_llm if present, otherwise create instance
        if hasattr(llm_class, "get_llm"):
            print("Here")
            return llm_class.get_llm(config)
        else:
            print("There")
            return llm_class(**config)

    def get_response(query_string):
        pass


class VLLM(dz_llm):
    """Concrete class for creating VLLMOpenAI instances."""

    def __init__(self, config):
        super().__init__()
        self.config = config
        # self.config = {
        #     "openai_api_key": "EMPTY",
        #     "openai_api_base": f"{cfg.SERVE_URL}/v1",
        #     "model_name": cfg.MODEL_PATH,
        #     "max_tokens": 512,
        #     **self._get_llm_specific_config(),
        # }
        print("VLLMOpenAI")

    def get_llm(self):
        return VLLMOpenAI(self.config)


class ChatOpenAI(dz_llm):
    """Concrete class for creating ChatOpenAI instances."""

    def __init__(self,config):
        super().__init__()
        self.config = config
        print(config)
        # self.config = {
        #     "model_name": cfg.MODEL_PATH,
        #     "temperature": 0.01,
        #     "openai_api_key": cfg.OPEANAI_KEY,
        #     "openai_organization": cfg.ORG_ID,
        #     "max_tokens": 512,
        #     **self._get_llm_specific_config(),
        # }
        print("ChatOpenAI")

    def get_llm(config):
        return ChatOpenAI(config)


class TGI(dz_llm):
    """Concrete class for creating HuggingFaceTextGenInference instances."""

    def __init__(self,config):
        super().__init__()
        print("TGI")
        self.config = config
        # return HuggingFaceTextGenInference(
        #     inference_server_url=config["SERVE_URL"],
        #     max_new_tokens=512,
        #     top_k=10,
        #     top_p=0.95,
        #     typical_p=0.95,
        #     temperature=0.01,
        #     repetition_penalty=1.03,
        #     streaming=True,
        # )
        

    def get_llm(self):
        return HuggingFaceTextGenInference(self.config)


class Bedrock(dz_llm):
    """Concrete class for creating Bedrock instances."""

    def __init__(self, config=None):
        super().__init__()
        self.config = config

    def get_llm(self):
        return Bedrock(self.config)


# Example usage
# llm_object = dz_llm()  # No parameters needed, object created based on config
# print(llm_object.get_llm())  # Prints an instance of the appropriate LLM class

# Optional: Use config override
specific_config = {"MODEL_API": "ChatOpenAI"}
config = {
            "MODEL_API": "ChatOpenAI",
            "model_name": "gpt-4-1106-preview",
            "temperature": 0.01,
            "openai_api_key": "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",
            "openai_organization": "org-EF2WIoQvY7Pt3k0ejIZzUQCS",
            "max_tokens": 512,
        }
chat_llm = dz_llm()
model = chat_llm.get_llm(config)
print(model)  # Prints ChatOpenAI instance with custom temperature
