from flask import jsonify
from command.command import DZCommand
from utils.prompt import help_message

class Help(DZCommand):

    def run(self, **kwargs):
        return jsonify({"asstresponse": help_message})





