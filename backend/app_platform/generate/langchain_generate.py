
import langchain.chat_models
from backend.app_platform.generate.generate import DZAbstractGenerate


class DZLangchainGenerate(DZAbstractGenerate):
    def __init__(self, config) -> None:
        super().__init__()
        self.MODEL_API = config['GENERATOR']['MODEL_API']
        llm_model = getattr(langchain.chat_models, str(self.MODEL_API))
        self.llm = llm_model(**config['ON_PREMISE']["MODEL_CONFIG"])

    def generate_response(self, input_text):
        response = self.llm.predict(input_text)
        return(response)

