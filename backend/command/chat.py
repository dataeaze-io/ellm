from backend.core.command import DZCommand
from flask import jsonify


class Chat(DZCommand):
    """A class representing a chat command for interacting with the assistant.

    Attributes
    ----------
        None

    Methods
    -------
        run(**kwargs): Executes the chat command.

    """

    def run(self, **kwargs):
        """Executes the chat command.

        Args:
        ----
            **kwargs (dict): A dictionary containing the session information,
                user input, RAG (Retriever, Answerer, Generator) model instance,
                and configuration settings.

        Returns:
        -------
            JSON response: A JSON response containing the assistant's response.

        Raises:
        ------
            KeyError: If required keys are missing in the kwargs dictionary.

        """
        # print(0, flush=True)
        # print("In chat run ", kwargs, flush=True)
        # try:
        #     kwargs["user_input"] = request.json["user_input"]
        # except:
        #     pass

        # print(kwargs['user_input'])

        try:
            # print(1, flush=True)
            session = kwargs["session"]
            # print(dir(session), flush=True)
            # print(session, flush=True)
            # print(2, flush=True)
            # question = kwargs["user_input"]
            question = " ".join(kwargs["user_input"][1:])
            # print(3, flush=True)
            rag = kwargs["rag"]
            # print(4, flush=True)
            # print(question, flush=True)
            if kwargs["user_input"][0] == "chat" and not question:
                session["mode"] = "chat"
                session["history"] = []
                return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Now you are in chat mode",
                        }})
            elif question:
                session["mode"] = "chat"
                session["history"] = []

            # print(5, flush=True)
            meter=kwargs["meter"]
            cfg = kwargs["cfg"]
            # print(6, flush=True)
            retrieve_no_chunks = cfg["VECTOR"]["RETRIEVE_NO_CHUNKS"]
            # print(7, flush=True)
            if "history" not in session:
                session["history"] = []
            assistant_response = rag.chat_response(question=question, history=session["history"], RETRIEVE_NO_CHUNKS=retrieve_no_chunks)
            # print(8, flush=True)
            username= session.get("profile", {}).get("email")
            # print(9, flush=True)
            meter(question, assistant_response, username)
            # print(10, flush=True)
            session["history"].append((question, assistant_response))
            # print(11, flush=True)
            # print('asdfgh ', session["history"], flush=True)
            # print('asst_response ', assistant_response, flush=True)
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": assistant_response,
                        }})
        except KeyError:
            # print('key error', e, flush=True)
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Sorry I am unable to answer the question at this time",
                        }})
        except Exception:
            # print('exception', e, flush=True)
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Sorry I am unable to answer the question at this time",
                        }})

    def __init__(self, *args, **kwargs) -> None:
        """Initializes a new instance of the Changes class.

        Parameters
        ----------
        - cfg (Dynaconf): The configuration object.
        - app (DZApplication): The application object.
        - *args: Variable length argument list.
        - **kwargs: Arbitrary keyword arguments.

        Returns
        -------
        None

        """
        # self.cfg = kwargs['cfg']
        # self.app = kwargs['app']
        super().__init__(*args, **kwargs)
        # print("In chat ", kwargs, flush=True)
        # self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
