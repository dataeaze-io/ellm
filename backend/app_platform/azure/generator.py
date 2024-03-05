
from backend.core.generator import AbstractGenrator
from langchain_community.chat_models.azure_openai import AzureChatOpenAI


class DzAzureChatOpenAI(AbstractGenrator,AzureChatOpenAI):
    def __init__(self,config) -> None:
        
        platform_name  = config['PLATFORM']
        
        azure_endpoint = config['GENERATOR']['AZURE_ENDPOINT']
        azure_key = config[platform_name]['AZURE_KEY']
        
        azure_deployment=config['GENERATOR']['AZURE_DEPLOYMENT']
        openai_api_version=config['GENERATOR']['OPENAI_API_VERSION']
        TEMPERATURE = config['GENERATOR']['TEMPERATURE']
        MAX_TOKENS = config['GENERATOR']['MAX_TOKENS']
        

        super().__init__(azure_endpoint = azure_endpoint,
                         api_key=azure_key,
                         azure_deployment = azure_deployment, 
                         openai_api_version=openai_api_version,
                         temperature=TEMPERATURE,
                         max_tokens=MAX_TOKENS)

    def generate_response(self, input_text):
        response = self.predict(input_text)
        return(response)
        
        
        
        