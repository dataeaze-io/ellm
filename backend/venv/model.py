import os 
import boto3
import torch
from torch import cuda, bfloat16
import transformers
import config as cfg 
from typing import Optional
from langchain.llms import VLLMOpenAI
from langchain.chat_models import ChatOpenAI
from langchain.llms import HuggingFaceTextGenInference
from langchain.llms.bedrock import Bedrock
from botocore.config import Config



def get_model(model_id, token, quant=True):
    print("Please wait while I load onto your gpu memory")
    model_config = transformers.AutoConfig.from_pretrained(
        model_id, use_auth_token=token
    )

    if quant:
        bnb_config = transformers.BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=bfloat16,
        )
        model = transformers.AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            config=model_config,
            device_map="auto",
            quantization_config=bnb_config,
            use_auth_token=token,
            torch_dtype=torch.bfloat16,
        )
    else:
        model = transformers.AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            config=model_config,
            device_map="auto",
            use_auth_token=token,
            torch_dtype=torch.bfloat16,
        )

    return model

def get_tokenizer(model_id, token):
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        model_id, use_auth_token=token
    )
    return tokenizer

def get_bedrock_client(
    assumed_role: Optional[str] = None,
    region: Optional[str] = None,
    runtime: Optional[bool] = True,
):
    """Create a boto3 client for Amazon Bedrock, with optional configuration overrides

    Parameters
    ----------
    assumed_role :
        Optional ARN of an AWS IAM role to assume for calling the Bedrock service. If not
        specified, the current active credentials will be used.
    region :
        Optional name of the AWS Region in which the service should be called (e.g. "us-east-1").
        If not specified, AWS_REGION or AWS_DEFAULT_REGION environment variable will be used.
    runtime :
        Optional choice of getting different client to perform operations with the Amazon Bedrock service.
    """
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


def get_llm():
    llm = None
    match cfg.MODEL_API:
        case "VLLM":
            llm = VLLMOpenAI(
                openai_api_key= "EMPTY",
                openai_api_base= f"{cfg.SERVE_URL}/v1",
                model_name= cfg.MODEL_PATH,
                max_tokens=512,
                )

        case "ChatOpenAI":
            llm = ChatOpenAI(
                model_name=cfg.MODEL_PATH,
                temperature=0.01,
                openai_api_key=cfg.OPEANAI_KEY,
                openai_organization = cfg.ORG_ID,
                max_tokens=512,
            )
        
        case "TGI":
            llm = HuggingFaceTextGenInference(
                inference_server_url = cfg.SERVE_URL,
                max_new_tokens=512,
                top_k=10,
                top_p=0.95,
                typical_p=0.95,
                temperature=0.01,
                repetition_penalty=1.03,
                streaming=True,
                )

        case "BEDROCK":
            os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
            boto3_bedrock = get_bedrock_client(
                assumed_role=os.environ.get("BEDROCK_ASSUME_ROLE", None),
                region=os.environ.get("AWS_DEFAULT_REGION", None)
                )
            llm = Bedrock(
                model_id=cfg.MODEL_PATH,
                client=boto3_bedrock,
                model_kwargs={"max_tokens_to_sample": 1000},
                )
        case _:
            llm = ChatOpenAI(
                model_name="gpt-3.5-turbo-16k",
                temperature=0.01,
                openai_api_key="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",
                max_tokens=512,
            )
    return llm