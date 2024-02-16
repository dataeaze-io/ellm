import importlib
from command.search_command import DZSearchCommand

class DZCommandHandler():
    
    def __init__(self, mode):
                
        self.mode = str(mode)
        self.command = getattr(importlib.import_module(__name__), "DZ"+self.mode+"Command")
        self._driver = self.command()
              
    def run(self, input_text):
        return self._driver.generate_response(input_text)

