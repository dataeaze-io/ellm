from utils.prompt import CHECKLIST_TEMPLATE
from flask import jsonify

from command.command import DZCommand


class DZChecklistCommand(DZCommand):

    def run(self, **kwargs):
        session = kwargs["session"]
        user_input=session["history"][0][1]
        generator = kwargs["generator"]
        try:
            user_input = CHECKLIST_TEMPLATE.format(text=user_input)
            res = generator.generate_response(user_input)
            # return res
        except Exception as e: 
            print(e)
            res =  "Sorry you have nothing to convert to checklist"
        
        a = jsonify({"asstresponse": res})
        return a
        
                # user_input = CHECKLIST_TEMPLATE.format(text=session["history"][0][1])
                # assistant_response = self.generator.generate_response(user_input)
                # return self.response_jsonify(assistant_response=assistant_response)