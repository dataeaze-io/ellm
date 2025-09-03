"""Chat history handler module with enhanced validation and list handling."""

import json
from datetime import datetime
from typing import Union, Dict, List, Any
from dynaconf import Dynaconf
from pytz import timezone
from pydantic import ValidationError
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.non_functional_block.chat_history.chat_history_schema import (
    ChatMessageData,
    FeedbackData,
    ChecklistFeedbackData
    )

chat_id_query = """SELECT MAX(chat_id) FROM chat_history; """
chat_update_query = """
    UPDATE chat_history
    SET message = :message,
        update_date = :update_date,
        mode = :mode,
        qa_context = :qa_context,
        doc_id = :doc_id
    WHERE chat_id = :chat_id;
"""

delete_message_query = """
    DELETE FROM chat_history 
    WHERE chat_id = :chat_id 
      AND chatname = :chat_name 
      AND username = :username;
"""

get_chat_query = """
    SELECT message 
    FROM chat_history 
    WHERE chat_id = :chat_id 
      AND chatname = :chatname 
      AND username = :username;
"""

get_chat_for_user_query = """
    SELECT chat_id, chatname 
    FROM chat_history 
    WHERE username = :username 
    ORDER BY chat_id DESC;
"""

save_chat_new_query = """
    INSERT INTO chat_history (username, chatname, message, creation_date, update_date, mode, qa_context, doc_id)
    VALUES (:username, :chatname, :message, :creation_date, :update_date, :mode, :qa_context, :doc_id)
    RETURNING chat_id;
"""

set_mode_in_session_query = """
    SELECT mode, qa_context, doc_id FROM chat_history WHERE
    chat_id = :chat_id AND chatname = :chatname AND username = :username; 
"""

store_like_feedback_query = """
    INSERT INTO like_feedback 
    (username, question, answer, is_answer_returned, feedback, feedback_details, creation_date)
    VALUES (:username, :question, :answer, :is_answer_returned, :feedback, :feedback_details, :creation_date)
"""

store_dislike_feedback_query = """
    INSERT INTO dislike_feedback 
    (username, question, answer, is_answer_returned, feedback, feedback_category, feedback_details, rating, correct_response, creation_date)
    VALUES (:username, :question, :answer, :is_answer_returned, :feedback, :feedback_category, :feedback_details, :rating, :correct_response, :creation_date)
"""

checklist_like_feedback_query = """
    INSERT INTO checklist_like_feedback (
        doc_id,
        username,
        question,
        section,
        recommended_checklist_point,
        recommended_audit_steps,
        feedback,
        feedback_details,
        checklist_id,
        audit_steps_id,
        creation_date
    ) VALUES (
        :doc_id,
        :username,
        :question,
        :section,
        :recommended_checklist_point,
        :recommended_audit_steps,
        :feedback,
        :feedback_details,
        :checklist_id,
        :audit_steps_id,
        :creation_date
    );
"""

checklist_dislike_feedback_query = """
    INSERT INTO checklist_dislike_feedback (
        doc_id,
        username,
        question,
        section,
        recommended_checklist_point,
        recommended_audit_steps,
        feedback,
        feedback_category,
        correct_response,
        feedback_details,
        rating,
        checklist_id,
        audit_steps_id,
        creation_date
    ) 
    VALUES (
        :doc_id,
        :username,
        :question,
        :section,
        :recommended_checklist_point,
        :recommended_audit_steps,
        :feedback,
        :feedback_category,
        :correct_response,
        :feedback_details,
        :rating,
        :checklist_id,
        :audit_steps_id,
        :creation_date
    );
"""

show_feedbacks_query = """
WITH latest_feedbacks AS (
    SELECT 
        'like' AS feedback_type, 
        clf.doc_id,
        clf.section, 
        clf.feedback, 
        NULL AS feedback_category, 
        NULL AS correct_response, 
        clf.feedback_details,
        NULL AS rating,
        clf.audit_steps_id AS audit_steps_id, 
        clf.checklist_id AS checklist_id,
        ROW_NUMBER() OVER (PARTITION BY clf.doc_id, clf.audit_steps_id, clf.checklist_id ORDER BY clf.id DESC) AS rn
    FROM checklist_like_feedback clf
    WHERE clf.username = :username AND clf.doc_id = :doc_id
    
    UNION ALL
    
    SELECT 
        'dislike' AS feedback_type, 
        cdf.doc_id, 
        cdf.section, 
        cdf.feedback, 
        cdf.feedback_category,
        cdf.correct_response,
        cdf.feedback_details,
        cdf.rating, 
        cdf.audit_steps_id AS audit_steps_id, 
        cdf.checklist_id AS checklist_id,
        ROW_NUMBER() OVER (PARTITION BY cdf.doc_id, cdf.audit_steps_id, cdf.checklist_id ORDER BY cdf.id DESC) AS rn
    FROM checklist_dislike_feedback cdf
    WHERE cdf.username = :username AND cdf.doc_id = :doc_id
)
SELECT 
    feedback_type, doc_id, section, feedback, feedback_category, 
    correct_response, feedback_details, rating, audit_steps_id, checklist_id
FROM latest_feedbacks
WHERE rn = 1;
"""

show_checklist_point_feedbacks_query = """
WITH combined_feedbacks AS (
    SELECT 
        'like' AS feedback_type, 
        feedback, 
        NULL AS feedback_category, 
        NULL AS correct_response, 
        feedback_details,
        NULL AS rating, 
        ROW_NUMBER() OVER (
            PARTITION BY doc_id, audit_steps_id, checklist_id 
            ORDER BY creation_date DESC
        ) AS rn
    FROM checklist_like_feedback
    WHERE username = :username 
      AND doc_id = :doc_id 
      AND checklist_id = :checklist_id

    UNION ALL

    SELECT 
        'dislike' AS feedback_type, 
        feedback, 
        feedback_category, 
        correct_response, 
        feedback_details,
        rating, 
        ROW_NUMBER() OVER (
            PARTITION BY doc_id, audit_steps_id, checklist_id 
            ORDER BY creation_date DESC
        ) AS rn
    FROM checklist_dislike_feedback
    WHERE username = :username 
      AND doc_id = :doc_id 
      AND checklist_id = :checklist_id
)
SELECT 
    feedback_type, 
    feedback, 
    feedback_category, 
    correct_response, 
    feedback_details, 
    rating
FROM combined_feedbacks
WHERE rn = 1;
"""

show_audit_steps_feedbacks_query = """
WITH combined_feedbacks AS (
    SELECT 
        'like' AS feedback_type, 
        feedback, 
        NULL AS feedback_category, 
        NULL AS correct_response, 
        feedback_details,
        NULL AS rating, 
        ROW_NUMBER() OVER (
            PARTITION BY doc_id, audit_steps_id 
            ORDER BY creation_date DESC
        ) AS rn
    FROM checklist_like_feedback
    WHERE username = :username 
      AND doc_id = :doc_id 
      AND audit_steps_id = :audit_steps_id

    UNION ALL

    SELECT 
        'dislike' AS feedback_type, 
        feedback, 
        feedback_category, 
        correct_response, 
        feedback_details,
        rating, 
        ROW_NUMBER() OVER (
            PARTITION BY doc_id, audit_steps_id 
            ORDER BY creation_date DESC
        ) AS rn
    FROM checklist_dislike_feedback
    WHERE username = :username 
      AND doc_id = :doc_id 
      AND audit_steps_id = :audit_steps_id
)
SELECT 
    feedback_type, 
    feedback, 
    feedback_category, 
    correct_response, 
    feedback_details, 
    rating
FROM combined_feedbacks
WHERE rn = 1;
"""



logger = logger.bind(phase="application")

class DZChatHistoryHandler:
    """Handler for DZChatHistoryHandler with enhanced validation and list handling."""

    def __init__(self: "DZChatHistoryHandler", user_db: dict, cfg: Dynaconf) -> None:
        """Initialize an instance of DZChatHistoryHandler.

        Parameters
        ----------
        cfg : Dynaconf
            The configuration object containing RDBMS settings.

        """
        self.user_db = user_db
        self.cfg = cfg

    def _validate_and_serialize_message(self, message: Union[str, Dict, List, Any]) -> str:
        """ 
        Validate and serialize message data to JSON string.
        
        Args:
            message: Message data to serialize (including Pydantic models)
            
        Returns:
            JSON string representation of the message
            
        Raises:
            ValueError: If serialization fails
        """
        try:
            # Handle Pydantic model instances
            if hasattr(message, 'model_dump') or hasattr(message, 'dict'):
                # For Pydantic v2 (model_dump) or v1 (dict)
                if hasattr(message, 'model_dump'):
                    message_dict = message.model_dump()
                else:
                    message_dict = message.dict()
                return json.dumps(message_dict)
            elif isinstance(message, dict):
                # Validate basic structure if it looks like a UI component
                if 'content_type' in message:
                    try:
                        ChatMessageData(**message)
                    except ValidationError as e:
                        logger.warning(f"UI component validation warning: {e}")
                        # Continue with serialization even if validation fails
                return json.dumps(message)
            elif isinstance(message, str):
                # Escape single quotes and convert to JSON
                escaped_message = str(message).replace("'", "''")
                return json.dumps(escaped_message)
            elif isinstance(message, list):
                # Handle list of objects (which might include Pydantic models)
                serializable_list = []
                for item in message:
                    if hasattr(item, 'model_dump') or hasattr(item, 'dict'):
                        # Handle Pydantic model in list
                        if hasattr(item, 'model_dump'):
                            serializable_list.append(item.model_dump())
                        else:
                            serializable_list.append(item.dict())
                    else:
                        serializable_list.append(item)
                return json.dumps(serializable_list)
            else:
                # Convert other types to string and then to JSON
                return json.dumps(str(message))
                
        except (TypeError, ValueError) as e:
            logger.error(f"Failed to serialize message: {e}")
            raise ValueError(f"Failed to process message data: {str(e)}")

    def _escape_sql_string(self, value: Union[str, None]) -> Union[str, None]:
        """
        Safely escape string values for SQL.
        
        Args:
            value: String value to escape
            
        Returns:
            Escaped string or None
        """
        if value is None:
            return None
        return str(value).replace("'", "''")

    def _parse_message_data(self, raw_data: Any) -> Any:
        """ 
        Parse message data from database, handling all possible formats including Pydantic models.
        
        Args:
            raw_data: Raw data from database
            
        Returns:
            Parsed message data
        """
        try:
            if isinstance(raw_data, str):
                # Try to parse JSON string
                try:
                    clean_json_str = raw_data.replace("''", '"')
                    parsed_result = json.loads(clean_json_str)
                    
                    # Check if the parsed result looks like a UI component and try to reconstruct
                    if isinstance(parsed_result, dict) and 'content_type' in parsed_result:
                        try:
                            # Try to validate as a known UI component type
                            content_type = parsed_result.get('content_type')
                            if content_type == 'DzSearchUiComponent':
                                from src.backend.non_functional_block.chat_history.chat_history_schema import DzSearchUiComponent
                                return DzSearchUiComponent(**parsed_result)
                            elif content_type == 'DzTextUiComponent':
                                from src.backend.non_functional_block.chat_history.chat_history_schema import DzTextUiComponent
                                return DzTextUiComponent(**parsed_result)
                            # Add other UI component types as needed
                            else:
                                return parsed_result
                        except (ImportError, ValidationError, TypeError) as e:
                            logger.warning(f"Could not reconstruct UI component: {e}")
                            return parsed_result
                    else:
                        return parsed_result
                        
                except (ValueError, SyntaxError) as e:
                    logger.error(f"Error parsing JSON string: {e}")
                    return raw_data  # Return as-is if can't parse
                    
            elif isinstance(raw_data, dict):
                # Already a dictionary, return as-is
                return raw_data
            elif isinstance(raw_data, list):
                # Handle list directly
                return raw_data
            else:
                # Handle other types
                logger.warning(f"Unexpected data type: {type(raw_data)}")
                return raw_data
                
        except Exception as e:
            logger.error(f"Error parsing message data: {e}")
            return raw_data

    def _get_existing_message(self, chat_id: int) -> List[Any]:
        """
        Get the existing message data from the database.
        
        Args:
            chat_id: The chat ID to retrieve the message for
            
        Returns:
            List containing existing messages, or empty list if none found
        """
        try:
            params = {"chat_id": chat_id}
            result = self.user_db.execute_query(
                "SELECT message FROM chat_history WHERE chat_id = :chat_id", 
                params=params
            )
            
            if result:
                # Assuming execute_query returns the message directly or as a list/dict
                # You may need to adjust this based on your database wrapper implementation
                existing_message_json = result if isinstance(result, str) else result.get('message', '[]')
                existing_messages = self._parse_message_data(existing_message_json)
                
                # Ensure we always return a list
                if isinstance(existing_messages, list):
                    return existing_messages
                else:
                    return [existing_messages]
            else:
                return []
                
        except Exception as e:
            logger.error(f"Failed to get existing message for chat_id {chat_id}: {e}")
            return []

    def _append_to_message_list(self, existing_messages: List[Any], new_message: Any) -> List[Any]:
        """
        Append new message to existing messages list.
        
        Args:
            existing_messages: List of existing messages
            new_message: New message to append
            
        Returns:
            Updated list with new message appended
        """
        # Make a copy to avoid modifying the original
        updated_messages = existing_messages.copy() if existing_messages else []
        updated_messages.append(new_message)
        return updated_messages
    
    def create_chat(self: "DZChatHistoryHandler", username: str, message: Union[str, Dict, Any], chatname: str, mode: str, qa_context: str, doc_id: str) -> int:
        """ 
        Create a new chat entry in the database.
        
        Args:
            username: The username of the chat creator
            message: String message, dictionary, or Pydantic model containing message data
            chatname: Name of the chat
            mode: Chat mode
            qa_context: QA context
            doc_id: Document ID
            
        Returns:
            int: The chat_id of the created chat entry
            
        Raises:
            ValueError: If chatname is None or if message serialization fails
            Exception: If database operation fails
        """
        if not chatname:
            raise ValueError("Chat name cannot be None")
        
        try:
            print(f"message before serialization: {message}",flush=True)
            
            # For new chat, always wrap single message in a list
            if not isinstance(message, list):
                message_list = [message]
            else:
                message_list = message
            
            # Serialize message data (now handles Pydantic models)
            message_json = self._validate_and_serialize_message(message_list)
            print(f"message after serialization: {message_json}",flush=True)
            
            # Escape single quotes in chatname for SQL safety
            chatname_formatted = self._escape_sql_string(chatname)
            
            # Get current timestamp in IST
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            
            params = {
                "username": username,
                "chatname": chatname_formatted,
                "message": message_json,
                "creation_date": creation_date,
                "update_date": creation_date,
                "mode": mode,
                "qa_context": qa_context,
                "doc_id": doc_id,
            }
            
            result = self.user_db.execute_query(save_chat_new_query, params=params)
            return result
            
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Failed to create chat: {e}")
            raise Exception(f"Failed to create chat: {str(e)}")

    def update_chat(self: "DZChatHistoryHandler", chat_id: int, new_message: Union[str, Dict, Any], mode: str, qa_context: str, doc_id: str) -> int:
        """
        Update an existing chat record by appending the new message to existing messages.
        
        Parameters
        ----------
        chat_id : int
            The ID of the chat to be updated.
        new_message : Union[str, Dict, Any]
            The new message content to append (string, dict, or Pydantic model).
        mode : str
            Chat mode
        qa_context : str
            QA context
        doc_id : str
            Document ID
            
        Returns
        -------
        int: The updated chat_id.
        """
        try:
            update_date = datetime.now(timezone("Asia/Kolkata"))
            
            # Get existing messages
            existing_messages = self._get_existing_message(chat_id)
            logger.info(f"Existing messages: {existing_messages}")
            
            # Append new message to existing messages
            updated_messages = self._append_to_message_list(existing_messages, new_message)
            logger.info(f"Updated messages after append: {updated_messages}")
            
            # Serialize the complete updated message list
            message_json = self._validate_and_serialize_message(updated_messages)
            
            logger.info(f"Final serialized message: {message_json}")
            
            params = {
                "message": message_json,
                "update_date": update_date,
                "chat_id": chat_id,
                "mode": mode,
                "qa_context": qa_context,
                "doc_id": doc_id
            }
            
            result = self.user_db.execute_query(chat_update_query, params=params)
            print(f"result...{result}")
            
            if result:
                return result
            else:
                raise Exception("Update operation returned no result")
                
        except Exception as e:
            logger.error(f"Failed to update chat: {e}")
            return "Failed to update chat, please check your query or data"

    def delete_chat(self: "DZChatHistoryHandler", chat_id: int,
                    chat_name: str, username: str) -> dict:
        """Delete a chat record.

        Parameters
        ----------
        chat_id : int
            The ID of the chat to be deleted.
        chat_name : str
            The name of the chat.
        username : str
            The username associated with the chat.

        Returns
        -------
        dict:
            A success message and the deleted chat_id.

        """
        try:
            chat_name = self._escape_sql_string(chat_name)
            params = {
                "chat_id": chat_id,
                "chat_name": chat_name,
                "username": username
            }
            self.user_db.execute_query(delete_message_query, params=params)
            return {
                "message": f"Chat with chat_id {chat_id} successfully deleted",
                "deleted_chat_id": chat_id,
            }
        except Exception as e:
            logger.error(f"Failed to delete chat: {e}")
            return {"error": f"Failed to delete chat: {str(e)}"}

    def get_specific_chats(self, username: str, chat_id: int, chatname: str) -> dict:
        """Get specific chats for a user by chat_id and chatname with enhanced parsing."""
        try:
            if not chatname:
                return {"error": "Chatname is missing in the session"}, 400

            # Escape single quotes for SQL safety
            chatname = self._escape_sql_string(chatname)
            params = {
                "chat_id": chat_id,
                "chatname": chatname,
                "username": username
            }

            result_set = self.user_db.execute_query(get_chat_query, params=params)

            if not result_set:
                return {"error": "No results found"}, 404

            try:
                serializable_results = []
                for row in result_set:
                    # Use the enhanced parsing method
                    parsed_result = self._parse_message_data(row[0])
                    serializable_results.append(parsed_result)

                if serializable_results:
                    # Handle the case where there's a single list result
                    if len(serializable_results) == 1 and isinstance(serializable_results[0], list):
                        return serializable_results[0]
                    else:
                        return serializable_results
                else:
                    return {"error": "No processable results"}, 404
                    
            except Exception as e:
                logger.error(f"Unexpected error during result processing: {e}")
                return {"error": "Unexpected error during result processing"}, 500
                
        except Exception as e:
            logger.error(f"Error in get_specific_chats: {e}")
            return {"error": "Key error occurred"}, 500

    def get_specific_chats1(self: "DZChatHistoryHandler",
                            username: str,
                            chatname: str) -> dict:
        """Retrieve specific chat messages based on username and chatname with enhanced parsing.

        Parameters
        ----------
        username : str
            The username associated with the chat.
        chatname : str
            The name of the chat.

        Returns
        -------
        dict:
            A dictionary containing messages associated with the specified chat.

        """
        try:
            if chatname is None:
                return {"error": "Chatname is missing in the session"}, 400

            try:
                chatname = self._escape_sql_string(chatname)
                chat_id_result = self.user_db.execute_query(chat_id_query)
                
                if chat_id_result:
                    chat_id = chat_id_result[0][0]
                else:
                    return {"error": "No chat ID found"}, 404
                    
                params = {
                    "chat_id": chat_id,
                    "chatname": chatname,
                    "username": username
                }

                result_set = self.user_db.execute_query(get_chat_query, params=params)
                if not result_set:
                    return {"error": "No results found"}, 404

                try:
                    serializable_results = []
                    for row in result_set:
                        # Use the enhanced parsing method
                        parsed_result = self._parse_message_data(row[0])
                        serializable_results.append(parsed_result)
                            
                    if serializable_results:
                        # Handle the case where there's a single list result
                        if len(serializable_results) == 1 and isinstance(serializable_results[0], list):
                            return serializable_results[0]
                        else:
                            return serializable_results
                    else:
                        return {"error": "No processable results"}, 404
                        
                except Exception as e:
                    logger.error(f"Unexpected error during result processing: {e}")
                    return {"error": "Error processing results"}, 500
                    
            except Exception as e:
                logger.error(f"Database error in get_specific_chats1: {e}")
                return {"error": "Database error occurred"}, 500
                
        except Exception as e:
            logger.error(f"Error in get_specific_chats1: {e}")
            return {"error": "Failed to get specific chats"}, 500

    def get_chats_for_user(self: "DZChatHistoryHandler", username: str) -> dict:
        """Retrieve a list of chats associated with a given username.

        Parameters
        ----------
        username : str
            The username for which chats are retrieved.

        Returns
        -------
        dict: A dictionary containing a list of chat
            names and IDs for the specified user.
        """
        # Ensure the username is provided
        if not username:
            return {"error": "Username is required"}

        try:
            params = {"username": username}
            result_set = self.user_db.execute_query(get_chat_for_user_query, params=params)

            # Check if result_set is empty
            if not result_set:
                return {"error": "No chats found for the specified user"}

            # Convert the result_set into a list of dictionaries with "id" and "name"
            chat_list = [{"id": chat[0], "name": chat[1]} for chat in result_set]

            # Return the result as a dictionary with a key "chats"
            return {"chats": chat_list}

        except Exception as e:
            logger.error(f"Failed to get chats for user: {e}")
            return {"error": "Failed to get chats."}, 500

    # Keep all the other methods the same (store_like_feedback, store_checklist_like_feedback, etc.)
    def store_like_feedback(self: "DZChatHistoryHandler",
                            username: str,
                            question: str,
                            answer: str,
                            feedback: str,
                            feedback_details: str) -> bool:
        """
        Stores 'like' feedback for a given question and answer.

        Args:
            username (str): Username providing feedback
            question (str): The question text.
            answer (str): The answer text or a JSON object.
            feedback (str): The feedback message.
            feedback_details (str): Additional feedback details.

        Returns:
            bool: True if feedback was stored successfully, False otherwise.
        """
        try:
            # Validate input data
            feedback_data = FeedbackData(
                username=username,
                question=question,
                feedback=feedback,
                feedback_details=feedback_details
            )

            creation_date = datetime.now(timezone("Asia/Kolkata"))
            is_answer_returned = bool(answer)
            answer_json = json.dumps(answer) if isinstance(answer, (dict, list)) else answer

            data = {
                "username": feedback_data.username,
                "question": feedback_data.question,
                "answer": answer_json,
                "is_answer_returned": is_answer_returned,
                "feedback": feedback_data.feedback,
                "feedback_details": feedback_data.feedback_details,
                "creation_date": creation_date
            }

            # Execute the query with parameters
            result = self.user_db.execute_query(store_like_feedback_query, data)
            return bool(result)
            
        except ValidationError as e:
            logger.error(f"Validation error in store_like_feedback: {e}")
            return False
        except Exception as e:
            logger.error(f"Error in store_like_feedback: {e}")
            return False

    def store_checklist_like_feedback(self, doc_id, username, question, section,
                                      recommended_checklist_point, recommended_audit_steps,
                                      feedback, feedback_details, checklist_id, audit_steps_id):
        """Store checklist like feedback with validation."""
        try:
            # Validate input data
            feedback_data = ChecklistFeedbackData(
                username=username,
                question=question,
                feedback=feedback,
                feedback_details=feedback_details,
                doc_id=doc_id,
                section=section,
                recommended_checklist_point=recommended_checklist_point,
                recommended_audit_steps=recommended_audit_steps,
                checklist_id=checklist_id,
                audit_steps_id=audit_steps_id
            )

            creation_date = datetime.now(timezone("Asia/Kolkata"))

            # Escape strings safely
            data = {
                "doc_id": feedback_data.doc_id,
                "username": feedback_data.username,
                "question": feedback_data.question,
                "section": self._escape_sql_string(feedback_data.section),
                "recommended_checklist_point": self._escape_sql_string(feedback_data.recommended_checklist_point),
                "recommended_audit_steps": self._escape_sql_string(feedback_data.recommended_audit_steps),
                "feedback": feedback_data.feedback,
                "feedback_details": self._escape_sql_string(feedback_data.feedback_details),
                "checklist_id": self._escape_sql_string(feedback_data.checklist_id),
                "audit_steps_id": self._escape_sql_string(feedback_data.audit_steps_id),
                "creation_date": creation_date
            }

            # Execute the parameterized query
            result = self.user_db.execute_query(checklist_like_feedback_query, params=data)
            return bool(result)
            
        except ValidationError as e:
            logger.error(f"Validation error in store_checklist_like_feedback: {e}")
            return False
        except Exception as e:
            logger.error(f"Error in store_checklist_like_feedback: {e}")
            return False

    def store_dislike_feedback(self: "DZChatHistoryHandler",
                               username: str,
                               question: str,
                               answer: str,
                               feedback: str,
                               feedback_category: str,
                               feedback_details: str,
                               rating: int,
                               correct_response: str) -> bool:
        """
        Stores 'dislike' feedback for a given question and answer.

        Args:
            username (str): Username providing feedback
            question (str): The question text.
            answer (str): The answer text or a JSON object.
            feedback (str): The feedback message.
            feedback_category (str): Category of the feedback.
            feedback_details (str): Additional feedback details.
            rating (int): Rating provided with the feedback.
            correct_response (str): Correct response if provided.

        Returns:
            bool: True if feedback was stored successfully, False otherwise.
        """
        try:
            # Validate basic input data
            feedback_data = FeedbackData(
                username=username,
                question=question,
                feedback=feedback,
                feedback_details=feedback_details
            )

            creation_date = datetime.now(timezone("Asia/Kolkata"))
            is_answer_returned = bool(answer)
            answer_json = json.dumps(answer) if isinstance(answer, (dict, list)) else answer

            # Data dictionary
            data = {
                "username": feedback_data.username,
                "question": feedback_data.question,
                "answer": answer_json,
                "is_answer_returned": is_answer_returned,
                "feedback": feedback_data.feedback,
                "feedback_category": feedback_category,
                "feedback_details": feedback_data.feedback_details,
                "rating": rating,
                "correct_response": correct_response,
                "creation_date": creation_date
            }

            # Execute the query with parameters
            result = self.user_db.execute_query(store_dislike_feedback_query, data)
            return bool(result)
            
        except ValidationError as e:
            logger.error(f"Validation error in store_dislike_feedback: {e}")
            return False
        except Exception as e:
            logger.error(f"Error in store_dislike_feedback: {e}")
            return False

    def store_checklist_dislike_feedback(self, doc_id, username, question, section,
                                         recommended_checklist_point, recommended_audit_steps,
                                         feedback, feedback_category, correct_response,
                                         feedback_details, rating, checklist_id, audit_steps_id):
        """Store checklist dislike feedback with validation."""
        try:
            # Validate input data
            feedback_data = ChecklistFeedbackData(
                username=username,
                question=question,
                feedback=feedback,
                feedback_details=feedback_details,
                doc_id=doc_id,
                section=section,
                recommended_checklist_point=recommended_checklist_point,
                recommended_audit_steps=recommended_audit_steps,
                checklist_id=checklist_id,
                audit_steps_id=audit_steps_id
            )

            creation_date = datetime.now(timezone("Asia/Kolkata"))

            # Escape strings safely
            data = {
                "doc_id": feedback_data.doc_id,
                "username": feedback_data.username,
                "question": feedback_data.question,
                "section": self._escape_sql_string(feedback_data.section),
                "recommended_checklist_point": self._escape_sql_string(feedback_data.recommended_checklist_point),
                "recommended_audit_steps": self._escape_sql_string(feedback_data.recommended_audit_steps),
                "feedback": feedback_data.feedback,
                "feedback_category": feedback_category,
                "correct_response": self._escape_sql_string(correct_response),
                "feedback_details": self._escape_sql_string(feedback_data.feedback_details),
                "rating": rating,
                "checklist_id": self._escape_sql_string(feedback_data.checklist_id),
                "audit_steps_id": self._escape_sql_string(feedback_data.audit_steps_id),
                "creation_date": creation_date
            }

            # Execute the parameterized query
            result = self.user_db.execute_query(checklist_dislike_feedback_query, params=data)
            return bool(result)
            
        except ValidationError as e:
            logger.error(f"Validation error in store_checklist_dislike_feedback: {e}")
            return False
        except Exception as e:
            logger.error(f"Error in store_checklist_dislike_feedback: {e}")
            return False

    def set_mode_in_session(self, chat_id: str, chatname: str, username: str) -> dict:
        """
        Retrieves and sets the mode, QA context, and document ID for a session from the database.

        Args:
            chat_id (str): The unique identifier for the chat session.
            chatname (str): The name of the chat.
            username (str): The email or username associated with the session.

        Returns:
            dict: A dictionary containing mode, qa_context, and doc_id values.
        """
        try:
            # Create a params dictionary instead of formatting the query string
            params = {
                "chat_id": chat_id,
                "chatname": chatname,
                "username": username
            }

            result = self.user_db.execute_query(set_mode_in_session_query, params=params)
            print(result)

            if result and len(result) > 0:
                result_dict = {
                    "mode": result[0][0],        # mode value from the first row
                    "qa_context": result[0][1],  # qa_context value from the first row
                    "doc_id": result[0][2]       # doc_id value from the first row
                }
                return result_dict
            return {"mode": None, "qa_context": None, "doc_id": None}
            
        except Exception as e:
            logger.error(f"Error in set_mode_in_session: {e}")
            return {"mode": None, "qa_context": None, "doc_id": None}

    def show_checklist_feedbacks(self: "DZChatHistoryHandler", username: str, doc_id: str) -> list[dict]:
        """
        Fetch feedback for a checklist associated with a specific document and user.

        Args:
            username (str): The username of the user requesting feedback.
            doc_id (str): The document ID for which feedback is being retrieved.

        Returns:
            list[dict]: A list of feedback entries as dictionaries.
        """
        try:
            # Create a params dictionary instead of formatting the query string
            params = {
                "username": username,
                "doc_id": doc_id
            }

            # Execute the query with params
            result = self.user_db.execute_query(show_feedbacks_query, params=params)

            if isinstance(result, list):
                # If result is a list of Row objects, convert each Row to a dictionary
                checklist_feedbacks = [r._asdict() if hasattr(r, '_asdict') else dict(r) for r in result]
                return checklist_feedbacks
            return []
            
        except Exception as e:
            logger.error(f"Error in show_checklist_feedbacks: {e}")
            return []

    def show_checklist_point_feedbacks(self: "DZChatHistoryHandler", username: str, doc_id: str, checklist_id: str) -> list[dict]:
        """
        Fetch feedback for a specific checklist point.

        Args:
            username (str): The username of the user requesting feedback.
            doc_id (str): The document ID associated with the feedback.
            checklist_id (str): The ID of the checklist point for which feedback is being retrieved.

        Returns:
            list[dict]: A list of feedback entries as dictionaries.
        """
        try:
            # Create a params dictionary instead of formatting the query string
            params = {
                "username": username,
                "doc_id": doc_id,
                "checklist_id": checklist_id
            }

            # Execute the query with params
            result = self.user_db.execute_query(show_checklist_point_feedbacks_query, params=params)

            if isinstance(result, list):
                # If result is a list of Row objects, convert each Row to a dictionary
                checklist_feedbacks = [r._asdict() if hasattr(r, '_asdict') else dict(r) for r in result]
                return checklist_feedbacks
            return []
            
        except Exception as e:
            logger.error(f"Error in show_checklist_point_feedbacks: {e}")
            return []

    def show_audit_steps_feedbacks(self: "DZChatHistoryHandler", username: str, doc_id: str, audit_steps_id: str) -> list[dict]:
        """
        Fetch feedback for specific audit steps.

        Args:
            username (str): The username of the user requesting feedback.
            doc_id (str): The document ID associated with the feedback.
            audit_steps_id (str): The ID of the audit step for which feedback is being retrieved.

        Returns:
            list[dict]: A list of feedback entries as dictionaries.
        """
        try:
            # Create a params dictionary instead of formatting the query string
            params = {
                "username": username,
                "doc_id": doc_id,
                "audit_steps_id": audit_steps_id
            }

            # Execute the query with params
            result = self.user_db.execute_query(show_audit_steps_feedbacks_query, params=params)

            if isinstance(result, list):
                # If result is a list of Row objects, convert each Row to a dictionary
                checklist_feedbacks = [r._asdict() if hasattr(r, '_asdict') else dict(r) for r in result]
                return checklist_feedbacks
            return []
            
        except Exception as e:
            logger.error(f"Error in show_audit_steps_feedbacks: {e}")
            return []