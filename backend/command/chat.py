from flask import jsonify
from backend.core.command import DZCommand
from backend.core.application import DZApplication
from dynaconf import Dynaconf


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

    def __init__(self, cfg: Dynaconf, app: DZApplication, *args, **kwargs) -> None:
        """
        Initializes a new instance of the Changes class.

        Parameters:
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns:
        None
        """
        self.cfg = cfg
        self.app = app
        super().__init__(cfg, app, *args, **kwargs)
