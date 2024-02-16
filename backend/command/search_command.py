

from command.command import DZCommand

class DZSearchCommand(DZCommand):

    def run(self, **kwargs):
        user_input = kwargs["user_input"]
        generator = kwargs["generator"]
        response = generator.generate_response(user_input)
        return(response)