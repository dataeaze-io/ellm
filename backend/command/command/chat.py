from flask import jsonify

from backend.command.core.command import DZCommand


class Chat(DZCommand):
    """
    A class representing a chat command for interacting with the assistant.

    Attributes:
        None

    Methods:
        run(**kwargs): Executes the chat command.
    """

    def run(self, **kwargs):
        """
        Executes the chat command.

        Args:
            **kwargs (dict): A dictionary containing the session information,
                user input, RAG (Retriever, Answerer, Generator) model instance,
                and configuration settings.

        Returns:
            JSON response: A JSON response containing the assistant's response.

        Raises:
            KeyError: If required keys are missing in the kwargs dictionary.
        """
        try:
            session = kwargs["session"]
            question = kwargs["user_input"]
            rag = kwargs["rag"]
            if question == '/chat':
                session['mode'] = 'chat'
                session['history'] = []
                return jsonify({"asstresponse": 'You are in Chat mode.'})
            meter=kwargs['meter']
            cfg = kwargs['cfg']
            retrieve_no_chunks = cfg['VECTOR']['RETRIEVE_NO_CHUNKS']
            assistant_response = rag.chat_response(question=question, history=session['history'], RETRIEVE_NO_CHUNKS=retrieve_no_chunks)
            username= session.get('profile', {}).get('email')
            meter(question, assistant_response, username)
            session['history'].append((question, assistant_response))
            print(session["history"], flush=True)
            return jsonify({"asstresponse": assistant_response})
        except KeyError as e:
            return jsonify({"error": f"KeyError: {e}"})
        except Exception as e:
            return jsonify({"error": f"An error occurred: {e}"})
