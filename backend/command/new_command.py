from flask import jsonify

from command.command import DZCommand

class DZNewCommand(DZCommand):

    def run(self, **kwargs):
        session = kwargs["session"]
        session["history"] = []
        print("cleared history")
        session["mode"] = "search"
        session["topic"] = "global"
        return jsonify({"asstresponse": "You have started a new chat with seach mode."})
