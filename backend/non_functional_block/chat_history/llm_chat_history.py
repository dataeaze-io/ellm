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
        self.checklist_command = cfg["CHECKLIST_COMMAND"]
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
            self.app.route("/store_like_feedback", methods=["POST"])(self.store_like_feedback)
            self.app.route("/store_dislike_feedback", methods=["POST"])(self.store_dislike_feedback)
        except KeyError:
            return jsonify("Error occurred while registering routes")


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
                user_msg = data["chat"][0]["text"]
                words = user_msg.split(" ")
                chatname = " ".join(words[:5])
                message = json.dumps(data, ensure_ascii=False)

                question_list = [
                    msg["text"] for msg in data["chat"] \
                        if msg.get("isUser") and
                        isinstance(msg.get("text"), str)
                ]

                data2 = json.loads(message)
                answer_returned_list = []

                # Extract the value based on the condition
                # if "isGraph" in data2["chat"][1] and data2["chat"][1]["isGraph"] or "isTable" in data2["chat"][1] and data2["chat"][1]["isTable"]:
                #     answer_returned_list.append(" ")
                # else:
                #     answer_returned_list.append(
                #         data2["chat"][1]["text"]["props"]["children"][1]["props"]["dangerouslySetInnerHTML"]["__html"],
                #     )

                chat_data = data2["chat"][1]
                is_graph = "isGraph" in chat_data and chat_data["isGraph"]
                is_table = "isTable" in chat_data and chat_data["isTable"]

                if is_graph or is_table:
                    answer_returned_list.append(" ")
                else:
                    answer_returned_list.append(
                        chat_data["text"]["props"]["children"][1]["props"]["children"],
                    )

                answer_list = answer_returned_list
                is_answer_returned = bool(answer_list)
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
            if self.session["login_type"] == "Google":
                username = self.session.get("profile", {}).get("email", "")
            elif self.session["login_type"] == "Microsoft":
                username = self.session.get("profile", {}).get("userPrincipalName", "")
            else:
                return "username not found"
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
            if self.session["login_type"] == "Google":
                username = self.session.get("profile", {}).get("email", "")
            elif self.session["login_type"] == "Microsoft":
                username = self.session.get("profile", {}).get("userPrincipalName", "")
            else:
                return "username not found"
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
            if self.session["login_type"] == "Google":
                username = self.session.get("profile", {}).get("email", "")
            elif self.session["login_type"] == "Microsoft":
                username = self.session.get("profile", {}).get("userPrincipalName", "")
            else:
                return "username not found"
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

            if self.session["login_type"] == "Google":
                username = self.session.get("profile", {}).get("email", "")
            elif self.session["login_type"] == "Microsoft":
                username = self.session.get("profile", {}).get("userPrincipalName", "")
            else:
                return "username not found"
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
            
    
    def store_like_feedback(self:"DZChatHistory") -> None:
        """
        Handles storing a 'like' feedback entry.
        
        Retrieves the JSON data from the request, extracts relevant fields,
        and calls `store_like_feedback` on `self.chat_handler` to save the feedback.

        Returns:
            A JSON response indicating success or failure.
        """
        try:
            data = request.get_json()     
            question = data.get("question")
            # answer = data.get("answer")
            feedback = data.get("feedback")            
            feedback_details = data.get("feedback_details")
            username = self.session.get("email", " ")
            command = self.session.get("command")
            
            if not question and not feedback and not feedback_details:
                return jsonify({"message": "question, feedback and feedback_details are required"}), 400
                       
            if command in self.checklist_command:
                section = data.get("section")
                doc_id = data.get("doc_id")
                recommended_checklist_point = data.get("recommended_checklist_point")  # None if not provided
                recommended_audit_steps = data.get("recommended_audit_steps")  # None if not provided
                checklist_id = data.get("checklist_id")
                audit_steps_id = data.get("audit_steps_id")
                
                if not section and not doc_id:
                    return jsonify({"message": "section and doc_is are required"}), 400
                
                if recommended_checklist_point and not checklist_id:
                    return jsonify({"message": "Checklist ID is required when recommended checklist point is provided"}), 400
                if recommended_audit_steps and not audit_steps_id:
                    return jsonify({"message": "Audit Steps ID is required when recommended audit steps are provided"}), 400
                
                
                result = self.chat_handler.store_checklist_like_feedback(
                    doc_id, username, question, section, 
                    recommended_checklist_point, recommended_audit_steps,
                    feedback, feedback_details,checklist_id,audit_steps_id
                )
                
            else:
                answer = data.get("answer")     
                if not answer:
                    return jsonify({"message": "Answer is required for non-checklist feedback"}), 400          
                # Attempt to store like feedback
                result = self.chat_handler.store_like_feedback(username, question, answer, feedback, feedback_details)

            if result:
                return jsonify({"message": "like feedback stored successfully"}), 200
            else:
                return jsonify({"message": "Failed to store like feedback"}), 400
        except Exception:
            print(f"Error in store_like_feedback", flush=True)
            return jsonify({"message": "An error occurred while processing like feedback"}), 500

    def store_dislike_feedback(self:"DZChatHistory") -> None:
        """
        Handles storing a 'dislike' feedback entry.
        
        Retrieves JSON data from the request, extracts relevant fields,
        and calls `store_dislike_feedback` on `self.chat_handler` to save the feedback.
        
        Returns:
            A JSON response indicating success or failure.
        """
        try:
            data = request.get_json()
            question = data.get("question")
            # answer = data.get("answer")
            feedback = data.get("feedback")
            feedback_category = data.get("feedback_category")
            feedback_details = data.get("feedback_details")
            rating = data.get("rating")
            correct_response = data.get("correct_response")
            username = self.session.get("email", " ")
            command = self.session.get("command")
            
            if not question and not feedback and not feedback_details and not feedback_category:
                return jsonify({"message": "feedback and feedback_details,feedback_category and question are required"}), 400
            
            if command in self.checklist_command:
                section = data.get("section")
                doc_id = data.get("doc_id")
                checklist_id = data.get("checklist_id")
                audit_steps_id = data.get("audit_steps_id")
                recommended_checklist_point = data.get("recommended_checklist_point")
                recommended_audit_steps = data.get("recommended_audit_steps")
                
                if not section and not doc_id:
                    return jsonify({"message": "Section  and doc_is are required for checklist feedback"}), 400
                
                if recommended_checklist_point and not checklist_id:
                    return jsonify({"message": "Checklist ID is required when recommended checklist point is provided"}), 400
                if recommended_audit_steps and not audit_steps_id:
                    return jsonify({"message": "Audit Steps ID is required when recommended audit steps are provided"}), 400
                
                result = self.chat_handler.store_checklist_dislike_feedback(
                    doc_id,username, question, section, 
                    recommended_checklist_point,
                    recommended_audit_steps, feedback, feedback_category, correct_response, feedback_details, rating,checklist_id,audit_steps_id
                )
            
            else:
                answer = data.get("answer")
                if not answer:
                    return jsonify({"message": "Answer is required for non-checklist feedback"}), 400
                # Attempt to store dislike feedback
                result = self.chat_handler.store_dislike_feedback(
                    username, question, answer, feedback, feedback_category, feedback_details, rating, correct_response
                )
            
            if result:
                return jsonify({"message": "Dislike feedback stored successfully"}), 200
            else:
                return jsonify({"message": "Failed to store dislike feedback"}), 400
        except Exception:
            print(f"Error in store_dislike_feedback", flush=True)
            return jsonify({"message": "An error occurred while processing dislike feedback"}), 500