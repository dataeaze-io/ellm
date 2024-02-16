from abc import ABC, ABCMeta, abstractmethod
import os
import boto3
import torch
from langchain import LLMChain
from langchain.llms import HuggingFaceTextGenInference
from langchain.llms import VLLMOpenAI
from langchain.chat_models import ChatOpenAI
from langchain.llms.bedrock import Bedrock
from torch import cuda, bfloat16
import transformers
from typing import Optional
# import config as cfg
# from model import get_bedrock_client
import importlib
from botocore.config import Config
from langchain.prompts.prompt import PromptTemplate
# from prompts import help_message


class AbstractGenerator(ABC):
    @abstractmethod
    def get_response(self,query_string):
        pass



class LangChainVLLM(AbstractGenerator):
    """Concrete class for creating VLLMOpenAI instances."""

    def __init__(self,config):
        super().__init__()
        print("VLLMOpenAI")
        self.llm = VLLMOpenAI(config)

    def get_response(self,query_string):
        return "LangchainVLLM response"
        return self.llm.generate(query_string)


class LangChainChatOpenAI(AbstractGenerator):
    """Concrete class for creating ChatOpenAI instances."""

    def __init__(self,config):
        super().__init__()
        print("ChatOpenAI")
        self.model_name=config.MODEL_PATH
        self.temperature=config.temperature
        self.openai_api_key=config.OPENAI_KEY
        self.openai_organization = config.ORG_ID
        self.max_tokens=config.max_tokens
        self.llm = ChatOpenAI(self.model_name,self.temperature,\
            self.openai_api_key,self.openai_organization,self.max_tokens)

    def get_prompt_response(self,prompt, input_variable = None):
        response = LLMChain(llm = self.llm, prompt = prompt).predict(query=input_variable)
        return response

    def get_chat_response(self, query_string, input_variable, vector_db):
        pass
        

class LangChainTGI(AbstractGenerator):
    """Concrete class for creating HuggingFaceTextGenInference instances."""

    def __init__(self,config):
        super().__init__()
        print("TGI")
        self.llm = HuggingFaceTextGenInference(**config)

    def get_response(self,query_string):
        return "LangchainTGI response"
        return self.llm.generate(query_string)

class LangChainBedrock(AbstractGenerator):
    """Concrete class for creating Bedrock instances."""
    def get_bedrock_client(
    assumed_role: Optional[str] = None,
    region: Optional[str] = None,
    runtime: Optional[bool] = True):
        if region is None:
            target_region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION"))
        else:
            target_region = region

        print(f"Create new client\n  Using region: {target_region}")
        session_kwargs = {"region_name": target_region}
        client_kwargs = {**session_kwargs}

        profile_name = os.environ.get("AWS_PROFILE")
        if profile_name:
            print(f"  Using profile: {profile_name}")
            session_kwargs["profile_name"] = profile_name

        retry_config = Config(
            region_name=target_region,
            retries={
                "max_attempts": 10,
                "mode": "standard",
            },
        )
        session = boto3.Session(**session_kwargs)

        if assumed_role:
            print(f"  Using role: {assumed_role}", end='')
            sts = session.client("sts")
            response = sts.assume_role(
                RoleArn=str(assumed_role),
                RoleSessionName="langchain-llm-1"
            )
            print(" ... successful!")
            client_kwargs["aws_access_key_id"] = response["Credentials"]["AccessKeyId"]
            client_kwargs["aws_secret_access_key"] = response["Credentials"]["SecretAccessKey"]
            client_kwargs["aws_session_token"] = response["Credentials"]["SessionToken"]

        if runtime:
            service_name='bedrock-runtime'
        else:
            service_name='bedrock'

        bedrock_client = session.client(
            service_name=service_name,
            config=retry_config,
            **client_kwargs
        )

        print("boto3 Bedrock client successfully created!")
        print(bedrock_client._endpoint)
        return bedrock_client

    def __init__(self, config=None):
        super().__init__()
        self.config = config
        self.bedrock_client = self.get_bedrock_client(
            assumed_role = os.environ.get("BEDROCK_ASSUME_ROLE", None),
            region=os.environ.get("AWS_DEFAULT_REGION", None)
        )
        self.llm = Bedrock(
            model_id=self.config["MODEL_PATH"],
            client=self.bedrock_client,
            model_kwargs={"max_tokens_to_sample": 1000},
        )

    def get_response(self,query_string):
        return "LangchainBedrock response"
        return self.llm.generate(query_string)

    def get_bedrock_client(
    assumed_role: Optional[str] = None,
    region: Optional[str] = None,
    runtime: Optional[bool] = True):
        if region is None:
            target_region = os.environ.get("AWS_REGION", os.environ.get("AWS_DEFAULT_REGION"))
        else:
            target_region = region

        print(f"Create new client\n  Using region: {target_region}")
        session_kwargs = {"region_name": target_region}
        client_kwargs = {**session_kwargs}

        profile_name = os.environ.get("AWS_PROFILE")
        if profile_name:
            print(f"  Using profile: {profile_name}")
            session_kwargs["profile_name"] = profile_name

        retry_config = Config(
            region_name=target_region,
            retries={
                "max_attempts": 10,
                "mode": "standard",
            },
        )
        session = boto3.Session(**session_kwargs)

        if assumed_role:
            print(f"  Using role: {assumed_role}", end='')
            sts = session.client("sts")
            response = sts.assume_role(
                RoleArn=str(assumed_role),
                RoleSessionName="langchain-llm-1"
            )
            print(" ... successful!")
            client_kwargs["aws_access_key_id"] = response["Credentials"]["AccessKeyId"]
            client_kwargs["aws_secret_access_key"] = response["Credentials"]["SecretAccessKey"]
            client_kwargs["aws_session_token"] = response["Credentials"]["SessionToken"]

        if runtime:
            service_name='bedrock-runtime'
        else:
            service_name='bedrock'

        bedrock_client = session.client(
            service_name=service_name,
            config=retry_config,
            **client_kwargs
        )

        print("boto3 Bedrock client successfully created!")
        print(bedrock_client._endpoint)
        return bedrock_client

class DZGenerator():
    def __init__(self,config):

        self.framework_name = config.framework_name
        self.model_api = config.model_api
        self.model_name = config.model_name
        self.model_api_key = config.model_api_key
        self.max_tokens = config.max_tokens
        
        
        self.generator_type = self.framework_name + self.model_api
        self.generator_class = getattr(importlib.import_module(__name__), self.generator_type)
        self.generator = self.generator_class(config)

    def get_response(self,query_string):
        return self.generator.get_prompt_response(query_string)

# specific_config = {"MODEL_API": "ChatOpenAI"}
# config = {
#             "framework_name":"LangChain",
#             "model_api":"ChatOpenAI",
#             "model_name": "gpt-4-1106-preview",
#             "temperature": 0.01,
#             "openai_api_key": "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",
#             "openai_organization": "org-EF2WIoQvY7Pt3k0ejIZzUQCS",
#             "max_tokens": 512,
#         }
# config = {  
#                 "framework_name":"LangChain",
#                 "model_api":"TGI",
#                 "inference_server_url":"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",
#                 "max_new_tokens":512,
#                 "top_k":10,
#                 "top_p":0.95,
#                 "typical_p":0.95,
#                 "temperature":0.01,
#                 "repetition_penalty":1.03,
#                 "streaming":True,
# }
# chat_llm = DZGenerator(config)

# template = """
#     What is your name? My name is {query}
# """
# prompt_template = PromptTemplate(
#     input_variables=["query"],
#     template=template
# )
# print(chat_llm.get_response(prompt_template))
