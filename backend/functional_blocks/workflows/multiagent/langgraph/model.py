import os

import boto3
from langchain_community.chat_models import BedrockChat
from langchain_groq import ChatGroq

os.environ["GROQ_API_KEY"] = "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"


def get_llama3_groq():
    GROQ_LLM = ChatGroq(
        model="llama3-70b-8192",
    )
    return GROQ_LLM


def get_llama3_bedrock():
    config = {
        "PLATFORM": "AWS",
        "AWS": {
            "ACCESS_KEY": "t2Rl4nuFJWCwvq2J5E+xnqFrChDwOW5C1JkG7pl7",
            "ACCESS_ID": "AKIATXE7IRNSV5SLMG3T",
        },
        "GENERATOR": {
            "MODEL_ID": "meta.llama3-70b-instruct-v1:0",
            # "MODEL_ID": "meta.llama2-13b-chat-v1",
            # "MODEL_ID": "anthropic.claude-3-sonnet-20240229-v1:0",
            "TEMPERATURE": 0.01,
            "MAX_TOKENS": 4056,
            "REGION_NAME": "us-west-2",
        },
    }

    bedrock_client = boto3.client(
        service_name="bedrock-runtime",
        aws_access_key_id=str(config["AWS"]["ACCESS_ID"]),
        aws_secret_access_key=str(config["AWS"]["ACCESS_KEY"]),
        region_name=str(
            config["GENERATOR"]["REGION_NAME"],
        ),
    )

    llm = BedrockChat(model_id=config["GENERATOR"]["MODEL_ID"], client=bedrock_client)
    return llm


if __name__ == "__main__":
    llm = get_llama3_groq()
    out = llm.invoke("who are you?")
    print(out)
