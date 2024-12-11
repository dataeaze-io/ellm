"""Chat history module."""


from backend.non_functional_block.chat_history.llm_core_chat_history_manager_handler import (
    DZChatHistoryHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session


class DZChatHistory:
    """Class representing chat history functionality."""

    def __init__(self: "DZChatHistory", cfg: Dynaconf,
                 app: Flask, session: session,circular_obj) -> None:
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
        self.circular_obj = circular_obj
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
            self.app.route("/delete_chat", methods=["POST"])(self.delete_chat)
            self.app.route("/save_chat", methods=["POST"])(self.save_chat)
            self.app.route("/get_chatnames_api", methods=["POST"])(self.set_chatnames)
            self.app.route("/store_like_feedback", methods=["POST"])(self.store_like_feedback)
            self.app.route("/store_dislike_feedback", methods=["POST"])(self.store_dislike_feedback)
        except KeyError:
            return jsonify("Error occurred while registering routes")

    def save_chat(self: "DZChatHistory") -> dict:
        """Save chat history for a user.

        Returns
        -------
            dict: JSON response indicating the result of the operation.
        """
        try:
            username = self.session.get("email")
            mode = self.session.get("mode",None)
            data = request.get_json(force=True)
            qa_context = session.get("qa_context_circular",None)
            doc_id = self.session.get("document_id",None)

            # Extract data
            chat_id = data.get("chatId")
            message = data.get("chatApiResponse")
            chatname = data.get("chatName")

            # Save chat based on the presence of chat_id
            if chat_id:
                result = self.chat_handler.update_chat(chat_id, message,mode,qa_context,doc_id)
            else:
                result = self.chat_handler.create_chat(username, message, chatname,mode,qa_context,doc_id)

            # Return response
            if result:
                return jsonify({"message": "Chat saved successfully"}), 200
            else:
                return {"error": "Failed to save chat."}, 500
        except KeyError:
            return {"error": "An error occurred:"}, 400


    def delete_chat(self: "DZChatHistory") -> dict:
        """Delete chat history for a user.

        Returns
        -------
            Response: JSON response indicating the result of the operation.

        """
        try:
            username = self.session.get("email","")
            data = request.get_json(force=True)
            chat_name = data.get("chatname")
            chat_id = data.get("chatid")
            return jsonify(self.chat_handler.delete_chat(chat_id, chat_name, username))
        except KeyError:
            return {"error": "An error occurred to delete chat"}, 400

    def get_chats_for_user(self: "DZChatHistory") -> dict:
        """Retrieve chat history for a user.

        Returns
        -------
            dict: JSON response containing the chat history for the user.

        """
        try:
            username = self.session.get("email" , "")
            result = self.chat_handler.get_chats_for_user(username)
            return jsonify(result)
        except KeyError:
            return {"error": "An error occurred in get chat"}, 400

    def get_specific_chats(self: "DZChatHistory") -> dict:
        """Retrieve specific chats for a user.

        # Returns
        # -------
        #     dict: JSON response containing specific chats for the user.

        """
        try:
            username = self.session.get("email","")
            chatname = self.session.get("chatname")
            chat_id = self.session.get("chatid")
            if chat_id is None:
                result = self.chat_handler.get_specific_chats1(username, chatname)
            else:
                result = self.chat_handler.get_specific_chats(username, chat_id, chatname)
            return jsonify(result)
        except KeyError:
            return {"error": "An error occurred in get message"}, 400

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
            self.set_mode_in_session()

        except KeyError:
            return {"error": "An error occurred in set chatname"}, 400
        except KeyError:
            return {"error": "An error occurred in set chatname"}, 400
        else:
            return {
                "message": "Chat name received and session variable set successfully",
            }, 200
            
    def set_mode_in_session(self: "DZChatHistory"):
        """
        Set the operational mode and session parameters for the chat based on the provided session details.

        This method retrieves the current chat mode, context, and document ID from the chat handler and updates 
        the session variables accordingly. If the mode is 'circularqa' and the required context and document ID 
        are present, it triggers the building of a vector database for the document.

        Args:
            self (DZChatHistory): The instance of the DZChatHistory class with access to the current session and chat handler.

        Side Effects:
            - Updates the `self.session` dictionary with new keys such as `qa_context_circular` and `mode`.
            - Calls the `build_vector_DB` method of the `self.circular_obj` object if conditions are met.

        Returns:
            None
        """

        chatname = self.session["chatname"] 
        chat_id = self.session["chatid"]
        username = self.session["email"]
        result = self.chat_handler.set_mode_in_session(chat_id,chatname,username)
        
        if result["mode"]  == 'circularqa':
            if result["qa_context"] and result["doc_id"]:
                self.session["qa_context_circular"] = result["qa_context"]
                self.session["mode"] = result["mode"]
                
                # Call build_vector_DB with the extracted values if conditions are met
                self.circular_obj.build_vector_DB(result["doc_id"])
        
        return None
    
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
            print("command.......",command,flush=True)
            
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
            print("command.......",command,flush=True)
            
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
    