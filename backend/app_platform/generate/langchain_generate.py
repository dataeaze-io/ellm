# from langchain import LLMChain
# from langchain.prompts.prompt import PromptTemplate
import langchain.chat_models
from app_platform.generate.generate import DZAbstractGenerate


class DZLangchainGenerate(DZAbstractGenerate):
    def __init__(self, config) -> None:
        super().__init__()
        llm_model = getattr(langchain.chat_models, str(config["MODEL_API"]))
        self.llm = llm_model(**config["MODEL_CONFIG"])

    def generate_response(self, input_text):
        response = self.llm.predict(input_text)
        return(response)

