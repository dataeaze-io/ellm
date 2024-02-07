import backend.config as conf

from langchain.chat_models import ChatOpenAI
from neo4j import GraphDatabase

import os 
import boto3
from typing import Optional
from langchain.llms.bedrock import Bedrock
from botocore.config import Config

# print(cfg.MODEL_API)

class PlatformServiceProvider:
    def __init__(self, config_file):
        self.config = config_file

    def get_service_instance(self):
        provider = self.config.SERVICE

        if provider.upper() == 'AZURE':
            return AzureService(self.config)
        elif provider.upper() == 'AWS':
            return AWSService(self.config)
        else:
            raise ValueError(f"Unsupported service provider: {provider}")
        
        
####..................................................................        
        
# Service classes for Azure and AWS
class AzureService:
    def __init__(self,config_file) -> None:
        self.cfg = config_file
        
    def perform_operation(self):
        print("Performing operation on Azure")
        
    def get_llm(self):
        
        llm = ChatOpenAI(
                model_name=self.cfg.MODEL_PATH,
                temperature=0.01,
                openai_api_key=self.cfg.OPEANAI_KEY,
                openai_organization = self.cfg.ORG_ID,
                max_tokens=512,
            )
        return llm
    
    def get_vector_database(self):
        pass
    
    def get_graph_database(self):
        neo4j_driver = GraphDatabase.driver(self.cfg.NEO4J_URI, auth=(self.cfg.NEO4J_USERNAME, self.cfg.NEO4J_PASSWORD))
        return neo4j_driver
    
    
###.................................................   

class AWSService:
    def __init__(self,config_file) -> None:
        self.cfg = config_file
                
    def perform_operation(self):
        print("Performing operation on AWS")
        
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
        
    def get_llm(self):
        os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
        boto3_bedrock = self.get_bedrock_client(
            assumed_role=os.environ.get("BEDROCK_ASSUME_ROLE", None),
            region=os.environ.get("AWS_DEFAULT_REGION", None)
            )
        llm = Bedrock(
            model_id=self.cfg.MODEL_PATH,
            client=boto3_bedrock,
            model_kwargs={"max_tokens_to_sample": 1000},
            )
        
        return llm
        
# usage
platform_service = PlatformServiceProvider(conf)
selected_service = platform_service.get_service_instance()

# Now you can use the selected service
selected_service.perform_operation()
p = selected_service.get_llm()
print("***********",p,"***********")
