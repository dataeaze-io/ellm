import importlib
from backend.app_platform.generate.langchain_generate import DZLangchainGenerate
# from generate.OpenAI_generate import ChatOpenAI

class DZGeneratorHandler():
    
    def __init__(self, config):
        
                
        self.generator = str(config['GENERATOR']['GENERATOR_CLASS_NAME'])
        self.generate = getattr(importlib.import_module(__name__), self.generator)
        self._driver = self.generate(config)
              
    def generate_response(self, input_text):
        return self._driver.generate_response(input_text)

