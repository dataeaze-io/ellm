
from command.command import DZCommand
from config.prompt import help_message

class DZHelpCommand(DZCommand):

    def run(self, **kwargs):
        return help_message





