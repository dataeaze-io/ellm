import importlib
# from command.search_command import DZSearchCommand
from command.compliance_command import DZComplianceCommand
from command.help_command import DZHelpCommand
from command.changes_command import DZChangesCommand


class DZCommandHandler():
    
    def __init__(self, mode):
                
        self.mode = str(mode)
        self.command = getattr(importlib.import_module(__name__), "DZ"+self.mode+"Command")
        self._driver = self.command()
              
    def run(self, **kwargs):
        return self._driver.run(**kwargs)

