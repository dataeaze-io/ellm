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
        self.llm = ChatOpenAI(
                    model_name=cfg.GPT_MODEL,
                    temperature=0.01,
                    openai_api_key=cfg.OPENAI_API_KEY,
                    max_tokens=512,
                )
    

    

