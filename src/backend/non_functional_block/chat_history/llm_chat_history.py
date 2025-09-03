"""Chat history module with Pydantic validation - Updated with DzSearchUiComponent."""

from src.backend.non_functional_block.chat_history.llm_core_chat_history_manager_handler import (
    DZChatHistoryHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session
from typing import Any, Dict, Union, List
from pydantic import BaseModel, ValidationError
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from typing import Tuple
from src.backend.core.handler import ui_component_handler
from src.backend.non_functional_block.chat_history.chat_history_schema import (
    MultipleUIComponentResponse,
    SaveChatRequest,
    DeleteChatRequest,
    LikeFeedbackRequest,
    DislikeFeedbackRequest,
    ShowChecklistFeedbackRequest,
    ShowInstantChecklistFeedbackRequest
)


class DZChatHistory:
    """Class representing chat history functionality with Pydantic validation."""

    def __init__(self: "DZChatHistory", cfg: Dynaconf, user_db: str,
                 app: Flask, session: session, circular_obj) -> None:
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
        self.user_db = user_db
        self.checklist_command = cfg["CHECKLIST_COMMAND"]
        self.circular_obj = circular_obj
        self.chat_handler = DZChatHistoryHandler(user_db=self.user_db, cfg=cfg)
        self.register_routes()

    def _validate_json_request(self, schema_class: BaseModel) -> tuple[bool, Union[BaseModel, Dict[str, Any]]]:
        """
        Validate incoming JSON request against a Pydantic schema.
        
        Args:
            schema_class: Pydantic model class for validation
            
        Returns:
            Tuple of (is_valid: bool, validated_data_or_errors)
        """
        try:
            data = request.get_json(force=True)
            logger.info("data........",data)
        except Exception:
            return False, {"error": "Invalid JSON in request body"}
        
        try:
            validated_data = schema_class(**data)
            return True, validated_data
        except ValidationError as e:
            return False, {
                "error": "Request validation failed",
                "details": {"validation_errors": str(e)}
            }
        except Exception as e:
            return False, {"error": f"Validation error: {str(e)}"}

    def _validate_single_ui_component(self, component: Dict[str, Any]) -> Tuple[bool, Union[Dict[str, Any], str]]:
        """Validate a single UI component."""
        return ui_component_handler(component)

    def _validate_chat_api_response(self, chat_response: Union[str, Dict[str, Any], List]) -> tuple[bool, Union[str, Dict[str, Any]]]:
        """
        Validate and process chatApiResponse based on its type and content_type.
        
        Args:
            chat_response: The chat API response to validate
            
        Returns:
            Tuple of (is_valid: bool, processed_response)
        """
        try:
            print("chat response...", chat_response, flush=True)
            
            # Handle Pydantic model instances FIRST (before dict check)
            if hasattr(chat_response, 'model_dump') or hasattr(chat_response, 'dict'):
                try:
                    # Convert Pydantic model to dictionary
                    if hasattr(chat_response, 'model_dump'):
                        chat_dict = chat_response.model_dump()
                    else:
                        chat_dict = chat_response.dict()
                    
                    # Now validate the dictionary representation
                    if 'content_type' in chat_dict:
                        is_valid, validated_component = self._validate_single_ui_component(chat_dict)
                        if not is_valid:
                            return False, {"validation_errors": validated_component}
                        return True, validated_component
                    else:
                        return True, chat_dict
                        
                except Exception as e:
                    logger.error(f"Error converting Pydantic model: {e}")
                    return False, {"validation_errors": f"Failed to process Pydantic model: {str(e)}"}
            
            # Handle string responses
            if isinstance(chat_response, str):
                return True, chat_response
            
            # Handle list responses (array of UI components)
            if isinstance(chat_response, list):
                validated_components = []
                for component in chat_response:
                    # Handle Pydantic models in list
                    if hasattr(component, 'model_dump') or hasattr(component, 'dict'):
                        try:
                            if hasattr(component, 'model_dump'):
                                component_dict = component.model_dump()
                            else:
                                component_dict = component.dict()
                            
                            if 'content_type' in component_dict:
                                is_valid, validated_component = self._validate_single_ui_component(component_dict)
                                if not is_valid:
                                    return False, {"validation_errors": f"Component validation failed: {validated_component}"}
                                validated_components.append(validated_component)
                            else:
                                validated_components.append(component_dict)
                        except Exception as e:
                            return False, {"validation_errors": f"Failed to process Pydantic model in list: {str(e)}"}
                            
                    elif isinstance(component, dict) and 'content_type' in component:
                        is_valid, validated_component = self._validate_single_ui_component(component)
                        if not is_valid:
                            return False, {"validation_errors": f"Component validation failed: {validated_component}"}
                        validated_components.append(validated_component)
                    else:
                        # Handle non-UI component items in the list
                        validated_components.append(component)
                
                return True, validated_components
            
            # Handle dictionary responses
            if isinstance(chat_response, dict):
                # Check if it's a UI component response
                if 'content_type' in chat_response:
                    is_valid, validated_component = self._validate_single_ui_component(chat_response)
                    if not is_valid:
                        return False, {"validation_errors": validated_component}
                    return True, validated_component
                
                # Check if it's a multiple components response
                if 'components' in chat_response:
                    try:
                        validated = MultipleUIComponentResponse(**chat_response)
                        return True, validated.dict()
                    except ValidationError as e:
                        return False, {"validation_errors": str(e)}
                
                # Generic dictionary response - allow it through
                return True, chat_response
            
            return False, {"validation_errors": f"Unsupported response type: {type(chat_response)}"}
            
        except Exception as e:
            logger.error(f"Error validating chat response: {e}")
            return False, {"validation_errors": f"Validation error: {str(e)}"}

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
            self.app.route("/show_checklist_feedback", methods=["POST"])(self.show_checklist_feedbacks)
            self.app.route("/show_instant_checklist_feedback", methods=["POST"])(self.show_instant_checklist_feedback)
        except KeyError:
            return jsonify("Error occurred while registering routes")

    def save_chat(self: "DZChatHistory") -> dict:
        """Save chat history for a user.

        Returns
        -------
            dict: JSON response indicating the result of the operation.
        """
        try:
            # Validate request data
            is_valid, validated_data = self._validate_json_request(SaveChatRequest)
            if not is_valid:
                return jsonify(validated_data), 400

            # Additional validation for chatApiResponse
            chat_response = validated_data.chatApiResponse
            response_valid, processed_response = self._validate_chat_api_response(chat_response)
            
            if not response_valid:
                return jsonify({
                    "error": "Chat API response validation failed",
                    "details": processed_response
                }), 400

            username = self.session.get("email")
            mode = self.session.get("mode", None)
            qa_context = session.get("qa_context_circular", None)
            doc_id = self.session.get("document_id", None)

            # Extract data
            chat_id = validated_data.chatId
            message = processed_response
            chatname = validated_data.chatName
            logger.info("mesage;;;",message)
            # Save chat based on the presence of chat_id
            if chat_id:
                logger.info("in chat id:",chat_id)
                result = self.chat_handler.update_chat(chat_id, message, mode, qa_context, doc_id)
            else:
                logger.info("in not...........")
                result = self.chat_handler.create_chat(username, message, chatname, mode, qa_context, doc_id)

            # Return response
            if result:
                session["mode"] = "question"
                return jsonify({"message": "Chat saved successfully"}), 200
            else:
                return {"error": "Failed to save chat."}, 500
        except Exception as e:
            logger.error(f"Error in save_chat: {e}")
            return {"error": f"An error occurred: {str(e)}"}, 400

    def delete_chat(self: "DZChatHistory") -> dict:
        """Delete chat history for a user.

        Returns
        -------
            Response: JSON response indicating the result of the operation.

        """
        try:
            # Validate request data
            is_valid, validated_data = self._validate_json_request(DeleteChatRequest)
            if not is_valid:
                return jsonify(validated_data), 400

            username = self.session.get("email", "")
            chat_name = validated_data.chatname
            chat_id = validated_data.chatid
            return jsonify(self.chat_handler.delete_chat(chat_id, chat_name, username))
        except Exception as e:
            logger.error(f"Error in delete_chat: {e}")
            return {"error": f"An error occurred to delete chat: {str(e)}"}, 400

    def get_chats_for_user(self: "DZChatHistory") -> dict:
        """Retrieve chat history for a user.

        Returns
        -------
            dict: JSON response containing the chat history for the user.

        """
        try:
            username = self.session.get("email", "")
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
            username = self.session.get("email", "")
            chatname = self.session.get("chatname")
            chat_id = self.session.get("chatid")
            if chat_id is None:
                result = self.chat_handler.get_specific_chats1(username, chatname)
            else:
                result = self.chat_handler.get_specific_chats(username, chat_id, chatname)
            session_result = self.chat_handler.set_mode_in_session(chat_id, chatname, username)
            self.session["mode"] = session_result["mode"]

            if session_result["mode"] == 'circularqa':
                if session_result["qa_context"] and session_result["doc_id"]:
                    self.session["qa_context_circular"] = session_result["qa_context"]
                    self.circular_obj.build_vector_DB(session_result["doc_id"])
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
        except KeyError:
            return {"error": "An error occurred in set chatname"}, 400
        except KeyError:
            return {"error": "An error occurred in set chatname"}, 400
        else:
            return {
                "message": "Chat name received and session variable set successfully",
            }, 200

    def store_like_feedback(self: "DZChatHistory") -> None:
        """
        Handles storing a 'like' feedback entry.
        
        Retrieves the JSON data from the request, extracts relevant fields,
        and calls `store_like_feedback` on `self.chat_handler` to save the feedback.

        Returns:
            A JSON response indicating success or failure.
        """
        try:
            # Validate request data
            is_valid, validated_data = self._validate_json_request(LikeFeedbackRequest)
            if not is_valid:
                return jsonify(validated_data), 400

            username = self.session.get("email", " ")
            command = self.session.get("command")

            if command in self.checklist_command:
                # Additional validation for checklist commands
                if not validated_data.section or not validated_data.doc_id:
                    return jsonify({"message": "section and doc_id are required"}), 400

                result = self.chat_handler.store_checklist_like_feedback(
                    validated_data.doc_id, username, validated_data.question, 
                    validated_data.section, validated_data.recommended_checklist_point, 
                    validated_data.recommended_audit_steps, validated_data.feedback, 
                    validated_data.feedback_details, validated_data.checklist_id,
                    validated_data.audit_steps_id
                )

            else:
                if not validated_data.answer:
                    return jsonify({"message": "Answer is required for non-checklist feedback"}), 400
                # Attempt to store like feedback
                result = self.chat_handler.store_like_feedback(
                    username, validated_data.question, validated_data.answer, 
                    validated_data.feedback, validated_data.feedback_details
                )

            if result:
                return jsonify({"message": "like feedback stored successfully"}), 200
            else:
                return jsonify({"message": "Failed to store like feedback"}), 400
        except Exception as e:
            logger.error(f"Error in store_like_feedback: {e}")
            return jsonify({"message": f"An error occurred while processing like feedback: {str(e)}"}), 500

    def store_dislike_feedback(self: "DZChatHistory") -> None:
        """
        Handles storing a 'dislike' feedback entry.
        
        Retrieves JSON data from the request, extracts relevant fields,
        and calls `store_dislike_feedback` on `self.chat_handler` to save the feedback.
        
        Returns:
            A JSON response indicating success or failure.
        """
        try:
            # Validate request data
            is_valid, validated_data = self._validate_json_request(DislikeFeedbackRequest)
            if not is_valid:
                return jsonify(validated_data), 400

            username = self.session.get("email", " ")
            command = self.session.get("command")
            logger.info("command.......", command)

            if command in self.checklist_command:
                # Additional validation for checklist commands
                if not validated_data.section or not validated_data.doc_id:
                    return jsonify({"message": "Section and doc_id are required for checklist feedback"}), 400

                result = self.chat_handler.store_checklist_dislike_feedback(
                    validated_data.doc_id, username, validated_data.question, 
                    validated_data.section, validated_data.recommended_checklist_point,
                    validated_data.recommended_audit_steps, validated_data.feedback, 
                    validated_data.feedback_category, validated_data.correct_response, 
                    validated_data.feedback_details, validated_data.rating, 
                    validated_data.checklist_id, validated_data.audit_steps_id
                )

            else:
                if not validated_data.answer:
                    return jsonify({"message": "Answer is required for non-checklist feedback"}), 400
                # Attempt to store dislike feedback
                result = self.chat_handler.store_dislike_feedback(
                    username, validated_data.question, validated_data.answer, 
                    validated_data.feedback, validated_data.feedback_category, 
                    validated_data.feedback_details, validated_data.rating, 
                    validated_data.correct_response
                )

            if result:
                return jsonify({"message": "Dislike feedback stored successfully"}), 200
            else:
                return jsonify({"message": "Failed to store dislike feedback"}), 400
        except Exception as e:
            logger.error(f"Error in store_dislike_feedback: {e}")
            return jsonify({"message": f"An error occurred while processing dislike feedback: {str(e)}"}), 500

    def show_checklist_feedbacks(self: "DZChatHistory") -> Dict[str, Any]:
        """
        Retrieve checklist feedback for a specific document and user.

        The method extracts `doc_id` from the request payload and retrieves the user's email 
        from the session. It then fetches the checklist feedback associated with the provided 
        document ID and user.

        Returns:
            Dict[str, Any]: JSON response containing checklist feedback details.

        Raises:
            BadRequest: If the request payload is missing required fields or is invalid.
        """
        try:
            # Validate request data
            is_valid, validated_data = self._validate_json_request(ShowChecklistFeedbackRequest)
            if not is_valid:
                return jsonify(validated_data), 400

            username = self.session.get("email", " ")
            result = self.chat_handler.show_checklist_feedbacks(username, validated_data.doc_id)
            return jsonify(result)
        except Exception as e:
            logger.error(f"Server error in show_checklist_feedbacks: {e}")
            return jsonify({"error": "An unexpected server error occurred. Please try again later."}), 500

    def show_instant_checklist_feedback(self: "DZChatHistory") -> Dict[str, Any]:
        """
        Retrieve feedback for a specific checklist point or audit step.

        The method extracts `doc_id`, `checklist_id`, and `audit_steps_id` from the request payload 
        and retrieves the user's email from the session. Depending on whether `checklist_id` or 
        `audit_steps_id` is provided, it fetches the feedback for the corresponding type.

        Returns:
            Dict[str, Any]: JSON response containing feedback details for the checklist point or 
            audit step.

        Raises:
            BadRequest: If the request payload is missing required fields or is invalid.
        """
        try:
            # Validate request data
            is_valid, validated_data = self._validate_json_request(ShowInstantChecklistFeedbackRequest)
            if not is_valid:
                return jsonify(validated_data), 400

            username = self.session.get("email", " ")
            
            if validated_data.checklist_id:
                result = self.chat_handler.show_checklist_point_feedbacks(
                    username, validated_data.doc_id, validated_data.checklist_id
                )
            elif validated_data.audit_steps_id:
                result = self.chat_handler.show_audit_steps_feedbacks(
                    username, validated_data.doc_id, validated_data.audit_steps_id
                )
            else:
                return jsonify({"error": "Either checklist_id or audit_steps_id is required"}), 400
            
            return jsonify(result)
        except Exception as e:
            logger.error(f"Server error in show_instant_checklist_feedback: {e}")
            return jsonify({"error": "An unexpected server error occurred. Please try again later."}), 500