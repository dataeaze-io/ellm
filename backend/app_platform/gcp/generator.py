from backend.core.generator import AbstractGenrator
from backend.core.mixin_text_connection import MixinTestConnection

from langchain_google_genai import ChatGoogleGenerativeAI

class DzChatGoogleGenerativeAI(AbstractGenrator,MixinTestConnection,ChatGoogleGenerativeAI):
    
    def __init__(self, config):
        
        platform = config['PLATFORM']
        
        model_name = config['GENERATOR']['MODEL_NAME']
        api_key = config[platform]['API_KEY']
        temperature=config['GENERATOR']['TEMPERATURE']
        max_tokens = config['GENERATOR']['MAX_TOKENS']
        super().__init__(google_api_key=api_key,model=model_name,\
                            temperature=temperature,
                            max_output_tokens=max_tokens)

    def generate_response(self, input_text):
        response = self.predict(input_text)
        return(response)
    
    def test_connection(self):
        try:
            if bool(self.invoke('What is aws?')):
                print('Connection to GCP generator succeed.')
                return True
            
        except ValueError as ve:
            print('Connection to GCP generator failed.')
            print("Error raised by GCP service: Please check your config file", ve)
        except Exception as e:
            print("Unexpected error occurred:", e)
            
        return False
        
        
        
        