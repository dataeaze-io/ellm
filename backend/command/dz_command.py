import importlib
from command.search_command import DZSearchCommand
from command.compliance_command import DZComplianceCommand
from command.help_command import DZHelpCommand
from command.changes_command import DZChangesCommand
from command.chat_command import DZChatCommand
from command.checklist_command import DZChecklistCommand
from command.new_command import DZNewCommand
# from command.action_command import DZActionCommand
# from command.reference_command import DZReferenceCommand

class DZCommandHandler():
    
    def __init__(self, mode):
                
        self.mode = str(mode)
        self.command = getattr(importlib.import_module(__name__), "DZ"+self.mode+"Command")
        self._driver = self.command()
              
    def run(self, **kwargs):
        return self._driver.run(**kwargs)

