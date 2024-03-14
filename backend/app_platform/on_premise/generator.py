from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_community.chat_models import ChatOpenAI

class DzChatOpenAI(AbstractGenrator,MixinTestConnection,ChatOpenAI):
    def __init__(self,config) -> None:
        
        platform_name  = config['PLATFORM']
        
        OPENAI_API_KEY= config[platform_name]['OPENAI_API_KEY']
        MODEL_NAME = config['GENERATOR']['MODEL_NAME']
        TEMPERATURE = config['GENERATOR']['TEMPERATURE']
        MAX_TOKENS = config['GENERATOR']['MAX_TOKENS']
        super().__init__(openai_api_key=OPENAI_API_KEY,
                         model_name=MODEL_NAME,
                         temperature=TEMPERATURE,
                         max_tokens=MAX_TOKENS)

    def generate_response(self, input_text):
        response = self.predict(input_text)
        return(response)
    
    def test_connection(self):
        try:
            if bool(self.invoke('What is openai?')):
                print('Connection to On_premise generator succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to On_premise generator failed.')
            print("Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
    
    

