from langchain.llms import VLLMOpenAI
from langchain.chat_models import ChatOpenAI
from langchain.llms import HuggingFaceTextGenInference
from langchain import LLMChain
from langchain.prompts.prompt import PromptTemplate

#local import
import app.config.config as cfg
from app.config.prompt import RAG_TEMPLATE

class LLMGenerator:

    def __init__(self):
        self.llm = self.get_llm()

        
    def get_llm(self):
        # llm = None
        if cfg.MODEL_API == "VLLM":
            llm = VLLMOpenAI(
                    openai_api_key= "EMPTY",
                    openai_api_base= f"{cfg.SERVE_URL}/v1",
                    model_name= cfg.MODEL_PATH,
                    max_tokens=512,
                    )
        elif cfg.MODEL_API == "ChatOpenAI":
            llm = ChatOpenAI(
                    model_name=cfg.GPT_MODEL,
                    temperature=0.01,
                    openai_api_key=cfg.OPENAI_API_KEY,
                    openai_organization = cfg.ORG_ID,
                    max_tokens=512,
                )
        elif cfg.MODEL_API == "TGI":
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
        elif cfg.MODEL_API == "BEDROCK":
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
        else:
            llm = ChatOpenAI(
                    model_name="gpt-3.5-turbo-16k",
                    temperature=0.01,
                    openai_api_key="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",
                    max_tokens=512,
                )
        return llm
            
