from flask import jsonify

from command.command import DZCommand
# from langchain.chains import ConversationalRetrievalChain


class DZChatCommand(DZCommand):

    def run(self, **kwargs):
        session = kwargs["session"]
        question = kwargs["user_input"]
        domain = kwargs["domain"]
        retriever = kwargs["retriever"]
        generator = kwargs["generator"]
        rag = kwargs["rag"]
        if question == '/chat':
            session['mode'] = 'chat'
            session['history'] = []
            a = jsonify({"asstresponse": 'You are in Chat mode.'})
            return a
        db = domain.get_vector_db()
        assistant_response = rag.rag_handler(db, session["history"], question,retriever, generator)
        session['history'].append((question, assistant_response))
        print(session["history"], flush=True)
        a = jsonify({"asstresponse": assistant_response})
        # assistant_response=self.response_jsonify([assistant_response])
        return a