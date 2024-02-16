
from command.command import DZCommand


class DZChecklistCommand(DZCommand):

    def run(self, **kwargs):
        user_input = kwargs["user_input"]
        generator = kwargs["generator"]
        try:
            res = generator.generate_response(user_input)
            return res
        except Exception as e: 
            print(e)
            return "Sorry you have nothing to convert to checklist"
        