"""Chat history module."""

import json

from backend.non_functional_block.chat_history.llm_core_chat_history_manager_handler import (
    DZChatHistoryHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session


class DZChatHistory:
    """Class representing chat history functionality."""

    def __init__(self: "DZChatHistory", cfg: Dynaconf,
                 app: Flask, session: session) -> None:
        """Initialize the DZChatHistory class.

        Parameters
        ----------
        cfg : Dynaconf
            Configuration settings for the chat history.
        app : Flask
            The Flask application instance.
        session : Session
            The session object for managing user sessions.

        Returns
        -------
            None

        """
        self.session = session
        self.app = app
        self.chat_handler = DZChatHistoryHandler(cfg=cfg)
        self.register_routes()

    def register_routes(self: "DZChatHistory") -> None:
        """Register routes for the Flask application.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        try:
            self.app.route("/get_chatnames", methods=["GET"])(self.get_chats_for_user)
            self.app.route("/get_messages", methods=["GET"])(self.get_specific_chats)
            self.app.route("/delete_chat", methods=["POST"])(self.delete_chat )
            self.app.route("/save_chat", methods=["POST"])(self.save_chat)
            self.app.route("/get_chatnames_api", methods=["POST"])(self.set_chatnames)
        except KeyError as e:
            return jsonify(f"Error occurred while registering routes: {e}")


    def save_chat_method(self: "DZChatHistory", username: str, data: dict) -> dict:
        """Save a chat record or updates an existing one in the database.

        Parameters
        ----------
        username : str
            The username associated with the chat.
        data : dict
               Dictionary containing chatId, messages, and chat details.

        Returns
        -------
        tuple: A tuple containing a response message and HTTP status code.

        """
        try:
            chat_id = data.get("chatId")
            chat = self.chat_handler.save_chat(chat_id, username)
            question_list = []
            answer_list = []

            if chat_id:
                existing_messages = json.loads(chat[0][3].get("chat"))
                new_messages = data.get("messages",[])

                new_messages = {"chat": new_messages}
                is_answer_returned = False

                for message_data in new_messages.get("chat",[]):
                    text = message_data.get("text")
                    is_user_message = message_data.get("isUser", False)

                    if is_user_message:
                        question_list.append(text)

                    elif isinstance(text, dict):
                        inner_html = text.get("props", {}).get("children", [])
                        for child in inner_html:
                            if isinstance(child, dict) and child.get("type") == "div":
                                answer_text = (child.get("props", {}).get
                                               ("dangerouslySetInnerHTML",
                                                {}).get("__html", ""))
                                if answer_text:
                                    answer_list.append(answer_text)
                                    is_answer_returned = True

                existing_messages["chat"] += new_messages["chat"]

                message = json.dumps(existing_messages,ensure_ascii=False)
                user_feedback_irrelevant_flag = False
                user_feedback_incorrect_flag = False
                self.chat_handler.update_chat(chat_id, message,
                                              question_list,
                                              answer_list,
                              is_answer_returned=is_answer_returned,
                              user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                              user_feedback_irrelevant_flag=user_feedback_irrelevant_flag)
            else:
                # Create a new chat record
                print("~~~~~0", data, flush=True)
                print("in save usernameeeeeee:",username,flush=True)
                user_msg = data["chat"][0]["text"]
                print("!!!", user_msg, flush=True)
                words = user_msg.split(" ")
                chatname = " ".join(words[:5])
                message = json.dumps(data, ensure_ascii=False)

                question_list = [
                    msg["text"] for msg in data["chat"] \
                        if msg.get("isUser") and
                        isinstance(msg.get("text"), str)
                ]

                data2 = json.loads(message)
                print("!!2", type(data2), flush=True)
                print("!!2", data2["chat"], flush=True)
                answer_returned_list = data2["chat"][1]["text"]["props"]["children"][1]["props"]["dangerouslySetInnerHTML"]["__html"]
                # print()

                answer_list = answer_returned_list
                print("*************", answer_list, flush=True)

                is_answer_returned = bool(answer_list)
                print("is_answer_returned",is_answer_returned,flush=True)
                user_feedback_incorrect_flag = False
                user_feedback_irrelevant_flag = False
                self.chat_handler.create_chat(username, message, chatname,
                                              question_list,
                                              answer_list=answer_list,
                                              is_answer_returned=is_answer_returned,
                              user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                              user_feedback_irrelevant_flag=user_feedback_irrelevant_flag)
                return {"message": "Chat saved successfully"}, 200
        except KeyError:
            return {"error":"""Invalid JSON format
                    or failed to process the request"""}, 400

    def delete_chat(self: "DZChatHistory") -> dict:
        """Delete chat history for a user.

        Returns
        -------
            Response: JSON response indicating the result of the operation.

        """
        try:
            if self.session['login_type'] == "Google":
                username = self.session.get("profile", {}).get("email", "")
                pass
            elif self.session['login_type'] == "Microsoft":
                username = self.session.get('profile', {}).get('userPrincipalName', "")
                print(f"recorded email: {username}", flush = True)
                pass
            else:
                pass
            data = request.get_json(force =True)
            chat_name = data.get("chatname")
            chat_id = data.get("chatid")
            return jsonify(self.chat_handler.delete_chat(chat_id, chat_name,username))
        except KeyError as e:
            return {"error": f"An error occurred to delete chat: {e}"}, 400

    def save_chat(self: "DZChatHistory") -> dict:
        """Save chat history for a user.

        Returns
        -------
            dict: JSON response indicating the result of the operation.

        """
        try:
            if self.session['login_type'] == "Google":
                username = self.session.get("profile", {}).get("email", "")
                pass
            elif self.session['login_type'] == "Microsoft":
                username = self.session.get('profile', {}).get('userPrincipalName', "")
                print(f"recorded email: {username}", flush = True)
                pass
            else:
                pass
            print("in save chat usernameeeeeee:",username,flush=True)
            data = request.get_json(force=True)
            result = self.save_chat_method(username,data)
            return jsonify(result)

        except KeyError as e:
            return {"error": f"An error occurred: {e}"}, 400

    def get_chats_for_user(self: "DZChatHistory") -> dict:
        """Retrieve chat history for a user.

        Returns
        -------
            dict: JSON response containing the chat history for the user.

        """
        try:
            if self.session['login_type'] == "Google":
                username = self.session.get("profile", {}).get("email", "")
                pass
            elif self.session['login_type'] == "Microsoft":
                username = self.session.get('profile', {}).get('userPrincipalName', "")
                print(f"recorded email: {username}", flush = True)
                pass
            else:
                pass
            print("usernameeeeeee:",username,flush=True)
            result = self.chat_handler.get_chats_for_user(username)
            return jsonify(result)
        except KeyError as e:
            return {"error": f"An error occurred: {e}"}, 400

    def get_specific_chats(self: "DZChatHistory") -> dict:
        """Retrieve specific chats for a user.

        Returns
        -------
            dict: JSON response containing specific chats for the user.

        """
        try:

            if self.session['login_type'] == "Google":
                username = self.session.get("profile", {}).get("email", "")
                pass
            elif self.session['login_type'] == "Microsoft":
                username = self.session.get('profile', {}).get('userPrincipalName', "")
                print(f"recorded email: {username}", flush = True)
                pass
            else:
                pass
            print("get specific usernameeeeeee:",username,flush=True)
            chatname = self.session.get("chatname")
            chat_id = self.session.get("chatid")
            if chat_id is None:
                result = self.chat_handler.get_specific_chats1(username,chatname)
            else:
                result = self.chat_handler.get_specific_chats(username,chat_id,chatname)
            return jsonify(result)
        except KeyError as e:
            return {"error": f"An error occurred: {e}"}, 400

    def set_chatnames(self: "DZChatHistory") -> dict:
        """Set chat names.

        Returns
        -------
            dict: JSON response indicating the result of the operation.

        """
        try:
            data = request.get_json()
            chat_name = data.get("chatName")
            chat_id = data.get("chatId")

            self.session["chatname"] = chat_name
            self.session["chatid"] = chat_id

        except KeyError as e:
            return {"error": f"An error occurred: {e}"}, 400
        else:
            return {
                "message": "Chat name received and session variable set successfully",
            }, 200
