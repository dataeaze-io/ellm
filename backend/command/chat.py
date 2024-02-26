from flask import jsonify

from command.command import DZCommand
# from langchain.chains import ConversationalRetrievalChain


class Chat(DZCommand):

    def run(self, **kwargs):
        session = kwargs["session"]
        question = kwargs["user_input"]
        # vector_db = kwargs["vector_db"]
        # generator = kwargs["generator"]
        rag = kwargs["rag"]
        if question == '/chat':
            session['mode'] = 'chat'
            session['history'] = []
            a = jsonify({"asstresponse": 'You are in Chat mode.'})
            return a
        
        # db = domain.get_vector_db()
        cfg = kwargs['cfg']
        retrieve_no_chunks = cfg['VECTOR']['RETRIEVE_NO_CHUNKS']
        assistant_response = rag.chat_response(question=question,history=session['history'],RETRIEVE_NO_CHUNKS = retrieve_no_chunks)
        # assistant_response = rag.rag_handler(vector_db = vector_db, chat_history = session["history"],question =  question, generator = generator)
        session['history'].append((question, assistant_response))
        print(session["history"], flush=True)
        a = jsonify({"asstresponse": assistant_response})
        # assistant_response=self.response_jsonify([assistant_response])
        return a