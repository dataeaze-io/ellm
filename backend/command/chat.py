"""Module for Chat command functionality."""

import contextlib
from typing import Mapping, Sequence

from backend.core.command import DZCommand
from flask import jsonify, request
from backend.license_manager.billing_spike_guard import BillingSpikeException
from backend.license_manager.billing_spike_guard import BillingSpikeException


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
        with contextlib.suppress(Exception):
                kwargs["user_input"] = request.json["user_input"]
        try:
            session = kwargs["session"]
            # question = kwargs["user_input"]
            question = " ".join(kwargs["user_input"][1:])
            rag = kwargs["rag"]
            if kwargs["user_input"].lower() == "/chat":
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

            meter=kwargs["meter"]
            cfg = kwargs["cfg"]
            retrieve_no_chunks = cfg["VECTOR"]["RETRIEVE_NO_CHUNKS"]
            if "history" not in session:
                session["history"] = []
            assistant_response = rag.chat_response(question=question, history=session["history"], RETRIEVE_NO_CHUNKS=retrieve_no_chunks)
            username= session.get("profile", {}).get("email")
            meter(question, assistant_response, username)
            session["history"].append((question, assistant_response))
            # print('asdfgh ', session["history"], flush=True)
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": assistant_response,
                        }})
        
        except BillingSpikeException as e:
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {
                    "asstresponse": str(e),
                }
            })
            
        except KeyError:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Sorry I am unable to answer the question at this time",
                        }})
        except Exception:
            return jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": "Sorry I am unable to answer the question at this time",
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

