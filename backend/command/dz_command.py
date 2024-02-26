import importlib
from command.search import Search
from command.compliance import Compliance
from command.help import Help
from command.changes import Changes
from command.chat import Chat
from command.checklist import Checklist
from command.new import New
from command.action import Action
from command.references import References
from command.info import Info

class DZCommandHandler():
    
    def __init__(self, mode):
                
        self.mode = str(mode)
        self.command = getattr(importlib.import_module(__name__), self.mode)
        self._driver = self.command()
              
    def run(self, **kwargs):
        return self._driver.run(**kwargs)