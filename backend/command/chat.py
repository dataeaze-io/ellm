"""Module for Chat command functionality."""

from typing import Mapping, Sequence

from flask import jsonify

from backend.core.command import DZCommand


class Chat(DZCommand):
    """A class representing a chat command for interacting with the assistant.

    Attributes
    ----------
        None

    Methods
    -------
        run(**kwargs): Executes the chat command.
    """

    def run(self: "Chat", **kwargs: Mapping) -> jsonify:
        """Execute the chat command.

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
        try:
            session = kwargs["session"]
            question = kwargs["user_input"]
            rag = kwargs["rag"]
            if question == "/chat":
                session["mode"] = "chat"
                session["history"] = []
                return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Now you are in chat mode",
                        }})
            meter=kwargs["meter"]
            cfg = kwargs["cfg"]
            retrieve_no_chunks = cfg["VECTOR"]["RETRIEVE_NO_CHUNKS"]
            if "history" not in session:
                session["history"] = []
            assistant_response = (rag.chat_response(question=question,
                                                    history=session["history"],
                                                    RETRIEVE_NO_CHUNKS=retrieve_no_chunks))
            username= session.get("profile", {}).get("email")
            meter(question, assistant_response, username)
            session["history"].append((question, assistant_response))
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": assistant_response,
                        }})
        except KeyError:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Sorry I am unable to \
                            answer the question at this time",
                        }})
        except Exception:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Sorry I am unable to \
                            answer the question at this time",
                        }})

    def __init__(self: "Chat", *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Changes class.

        Args:
        ----
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
        -------
            None

        """
        super().__init__(*args, **kwargs)

