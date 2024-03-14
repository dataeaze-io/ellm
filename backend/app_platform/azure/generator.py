from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.chat_models.azure_openai import AzureChatOpenAI


class DzAzureChatOpenAI(AbstractGenrator,MixinTestConnection,AzureChatOpenAI):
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
    
    def test_connection(self):
        try:
            if bool(self.invoke('What is aws?')):
                print('Connection to Azure generator succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to Azure generator failed.')
            print("Error raised by Azure service: Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
        
        
        
        