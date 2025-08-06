"""chat history handler module."""

import json
from datetime import datetime
from typing import Union,Dict

from dynaconf import Dynaconf
from pytz import timezone
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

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
set_mode_in_session_query = """SELECT mode, qa_context, doc_id FROM chat_history WHERE
                    chat_id = :chat_id AND chatname = :chatname AND username = :username; """
        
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
    """Handler for DZChatHistoryHandler."""

    def __init__(self: "DZChatHistoryHandler", user_db: dict,cfg: Dynaconf) -> None:
        """Initialize an instance of DZChatHistoryHandler.

        Parameters
        ----------
        cfg : Dynaconf
            The configuration object containing RDBMS settings.

        """

        self.user_db=user_db
        self.cfg = cfg

    def create_chat(self, username: str, message: Union[str, Dict], 
                chatname: str, mode: str, qa_context: str, doc_id: str) -> int:
        """FIXED: Improved JSON handling to prevent parsing issues."""
        if not chatname:
            raise ValueError("Chat name cannot be None")

        try:
            # FIXED: Consistent JSON serialization without double-encoding
            if isinstance(message, dict):
                message_json = json.dumps(message, ensure_ascii=False)
            else:
                # FIXED: Don't double-encode strings
                message_json = json.dumps(str(message), ensure_ascii=False)
            
            # FIXED: Don't manually escape quotes - use parameterized queries
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            params = {
                "username": username,
                "chatname": chatname,  # Let database handle escaping
                "message": message_json,
                "creation_date": creation_date,
                "update_date": creation_date,
                "mode": mode,
                "qa_context": qa_context,
                "doc_id": doc_id,
            }

            result = self.user_db.execute_query(save_chat_new_query, params=params)
            return result

        except (TypeError, ValueError) as e:
            raise ValueError(f"Failed to process message data: {e}")
        except Exception as e:
            raise Exception(f"Failed to create chat: {e}")

    def update_chat(self, chat_id: int, message: str, mode: str, qa_context: str, doc_id: str) -> int:
        """FIXED: Improved update method with consistent JSON handling."""
        try:
            update_date = datetime.now(timezone("Asia/Kolkata"))

            # FIXED: Consistent JSON serialization
            if isinstance(message, dict):
                message_json = json.dumps(message, ensure_ascii=False)
            else:
                message_json = json.dumps(str(message), ensure_ascii=False)
            
            logger.info("message : ", message_json)
            
            # FIXED: Use parameterized query instead of string formatting
            params = {
                "message": message_json,
                "update_date": update_date,
                "chat_id": chat_id,
                "mode": mode,
                "qa_context": qa_context,
                "doc_id": doc_id
            }
            
            result = self.user_db.execute_query(chat_update_query, params=params)
            logger.info("result...", result)
            if result:
                return result
        except KeyError:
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
        chat_name = chat_name.replace("'", "''")
        params = {
            "chat_id": chat_id,
            "chat_name": chat_name,
            "username": username
        }
        self.user_db.execute_query(delete_message_query, params=params)
        return {
        "message": f"Chat with chat_id {chat_id} \
        successfully deleted",
        "deleted_chat_id": chat_id,
        }
    
    def get_specific_chats(self, username: str, chat_id: int, chatname: str) -> dict:
        try:
            if not chatname:
                return {"error": "Chatname is missing in the session"}, 400

            chatname = chatname.replace("'", "''")
            params = {
                "chat_id": chat_id,
                "chatname": chatname,
                "username": username
            }

            result_set = self.user_db.execute_query(get_chat_query, params=params)

            if not result_set:
                return {"error": "No results found"}, 404

            # ADD THIS DEBUGGING SECTION
            logger.info("=== DEBUGGING RAW DATABASE CONTENT ===")
            for i, row in enumerate(result_set):
                raw_data = row[0]
                logger.info(f"Row {i}:")
                logger.info(f"  Type: {type(raw_data)}")
                logger.info(f"  Length: {len(str(raw_data)) if raw_data else 'None'}")
                logger.info(f"  First 200 chars: {repr(str(raw_data)[:200])}")
                logger.info(f"  Starts with: {str(raw_data)[:10] if raw_data else 'None'}")
                logger.info(f"  Ends with: {str(raw_data)[-10:] if raw_data else 'None'}")
                logger.info("---")
            logger.info("=== END DEBUG ===")

            try:
                serializable_results = []
                parsing_errors = []
                
                for i, row in enumerate(result_set):
                    message_data = row[0]
                    parsed_result = None
                    
                    if isinstance(message_data, dict):
                        parsed_result = message_data
                    elif isinstance(message_data, str):
                        parsed_result = self._try_parse_json(message_data, i, parsing_errors)
                    else:
                        parsing_errors.append(f"Row {i}: Unexpected type {type(message_data)}")

                    if parsed_result is not None:
                        serializable_results.append(parsed_result)

                if parsing_errors:
                    logger.info(f"JSON parsing errors: {parsing_errors}")

                if serializable_results:
                    if isinstance(serializable_results, list) and len(serializable_results) == 1 and isinstance(serializable_results[0], list):
                        return serializable_results[0]
                    else:
                        return serializable_results 
                else:
                    error_detail = f"No processable results from {len(result_set)} rows"
                    if parsing_errors:
                        error_detail += f". Errors: {len(parsing_errors)} parsing failures"
                    return {"error": error_detail}, 404      
                    
            except Exception as e:
                logger.info("Unexpected error during result processing", e)
                return {"error": "Unexpected error during result processing"}, 500
                
        except KeyError as e:
            logger.info(f"KeyError in get_specific_chats: {e}")
            return {"error": "Key error occurred"}, 500

    def _try_parse_json(self, json_str: str, row_index: int, error_list: list):
        """Helper method with detailed debugging for each parsing attempt."""
        
        logger.info(f"=== PARSING ATTEMPTS for Row {row_index} ===")
        
        # Strategy 1: Direct JSON parsing
        try:
            result = json.loads(json_str)
            logger.info(f"SUCCESS: Strategy 1 (direct JSON.loads)")
            return result
        except (ValueError, json.JSONDecodeError) as e:
            logger.info(f"FAILED: Strategy 1 - {e}")

        # Strategy 2: Python literal evaluation (THIS WILL FIX YOUR ISSUE)
        try:
            import ast
            result = ast.literal_eval(json_str)
            logger.info(f"SUCCESS: Strategy 2 (Python literal_eval)")
            return result
        except (ValueError, SyntaxError) as e:
            logger.info(f"FAILED: Strategy 2 - {e}")

        # Strategy 3: Replace single quotes with double quotes for JSON
        try:
            # More intelligent quote replacement for JSON
            import re
            # Replace single quotes around keys and string values with double quotes
            fixed_json = re.sub(r"'([^']*)':", r'"\1":', json_str)  # Fix keys
            fixed_json = re.sub(r":\s*'([^']*)'", r': "\1"', fixed_json)  # Fix values
            logger.info(f"Strategy 3 - After quote replacement: {repr(fixed_json[:100])}")
            result = json.loads(fixed_json)
            logger.info(f"SUCCESS: Strategy 3 (smart quote replacement)")
            return result
        except (ValueError, json.JSONDecodeError) as e:
            logger.info(f"FAILED: Strategy 3 - {e}")

        # Strategy 4: Replace '' with "
        try:
            clean_json_str = json_str.replace("''", '"')
            logger.info(f"Strategy 4 - After replacement: {repr(clean_json_str[:100])}")
            result = json.loads(clean_json_str)
            logger.info(f"SUCCESS: Strategy 4 (replace '' with \")")
            return result
        except (ValueError, json.JSONDecodeError) as e:
            logger.info(f"FAILED: Strategy 4 - {e}")

        # Strategy 5: Handle double-encoded JSON
        try:
            first_decode = json.loads(json_str)
            logger.info(f"Strategy 5 - First decode result: {type(first_decode)}")
            if isinstance(first_decode, str):
                result = json.loads(first_decode)
                logger.info(f"SUCCESS: Strategy 5 (double-encoded JSON)")
                return result
            return first_decode
        except (ValueError, json.JSONDecodeError) as e:
            logger.info(f"FAILED: Strategy 5 - {e}")

        # Strategy 6: Plain string wrapper
        if not json_str.strip().startswith(('{', '[', '"')):
            logger.info(f"SUCCESS: Strategy 6 (plain string wrapper)")
            return {"message": json_str}

        # All failed - show detailed info
        logger.info(f"ALL STRATEGIES FAILED for: {repr(json_str[:200])}")
        error_list.append(f"Row {row_index}: All parsing failed for: {json_str[:50]}...")
        return None

    def get_specific_chats1(self: "DZChatHistoryHandler",
                            username: str,
                            chatname: str) -> dict:
            """Retrieve specific chat messages based on chat_id, chatname, and username.

            Parameters
            ----------
            username : str
                The username associated with the chat.
            chat_id : int
                The ID of the chat.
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
                    chatname = chatname.replace("'", "''")
                    chat_id_result = self.user_db.execute_query(chat_id_query)
                    if chat_id_result:
                            chat_id = chat_id_result[0][0]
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
                            if isinstance(row[0], str):
                                try:
                                    # parsed_result = ast.literal_eval(row[0])  # Convert string to dict
                                    clean_json_str = row[0].replace("''", '"')
                                    parsed_result = json.loads(clean_json_str)
                                    serializable_results.append(parsed_result)
                                except (ValueError, SyntaxError) as e:
                                    logger.info(f"Error parsing row {row}: {e}")
                            elif isinstance(row[0], dict):
                                serializable_results.append(row[0])
                            else:
                                logger.info(f"Unexpected row type: {type(row[0])} -> {row[0]}")
                        if serializable_results:
                            if isinstance(serializable_results, list) and len(serializable_results) == 1 and isinstance(serializable_results[0], list):
                                return serializable_results[0]
                            else:
                                return serializable_results 
                        else:
                            return {"error": "No processable results"}, 404  
                    except Exception:
                        logger.info("Unexpected error during result processing")
                        return {"error in get chat"}, 500
                except KeyError:
                    return {"error  in get chat"}, 500
            except Exception as e:
                logger.info(f"Error in get_specific_chats1: {e}")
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

        except Exception:
            # Catch and return any exception as an error
            return {"error": "Failed to get chats."}, 500
    
    def store_like_feedback(self: "DZChatHistoryHandler", 
        username:str,
        question: str,
        answer: str,
        feedback: str,
        feedback_details: str
    ) -> None:
        """
        Stores 'like' feedback for a given question and answer.

        Args:
            question (str): The question text.
            answer (str): The answer text or a JSON object.
            feedback (str): The feedback message.
            feedback_details (str): Additional feedback details.

        Returns:
            bool: True if feedback was stored successfully, False otherwise.
        """
        try:
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            is_answer_returned = bool(answer)
            answer_json = json.dumps(answer) if isinstance(answer, (dict, list)) else answer

            data = {
            "username": username,
            "question": question,
            "answer": answer_json,
            "is_answer_returned": is_answer_returned,
            "feedback": feedback,
            "feedback_details": feedback_details,
            "creation_date": creation_date
             }

            # Execute the query with parameters
            result = self.user_db.execute_query(store_like_feedback_query, data)
            return bool(result)
        except Exception as e:
            logger.info(f"Error in store_like_feedback: {e}")
            return False
        
    def store_checklist_like_feedback(self,doc_id,username, question, section, 
                        recommended_checklist_point,recommended_audit_steps,feedback, feedback_details,checklist_id,audit_steps_id):
        
        creation_date = datetime.now(timezone("Asia/Kolkata"))
        
        if recommended_checklist_point is not None and checklist_id is not None:
            # Replace single quote with two single quotes to escape it
            recommended_checklist_point = recommended_checklist_point.replace("'", "''")
            checklist_id = checklist_id.replace("'", "''")
            

        if recommended_audit_steps is not None and audit_steps_id is not None:
            # Replace single quote with two single quotes to escape it
            recommended_audit_steps = recommended_audit_steps.replace("'", "''")
            audit_steps_id = audit_steps_id.replace("'", "''")
                    
        data = {
            "doc_id": doc_id,
            "username": username,
            "question": question,
            "section": section.replace("'", "''"),  # Escape if needed
            "recommended_checklist_point": recommended_checklist_point.replace("'", "''") if recommended_checklist_point else None,
            "recommended_audit_steps": recommended_audit_steps.replace("'", "''") if recommended_audit_steps else None,
            "feedback": feedback,
            "feedback_details": feedback_details.replace("'", "''"),
            "checklist_id": checklist_id.replace("'", "''") if checklist_id else None,
            "audit_steps_id": audit_steps_id.replace("'", "''") if audit_steps_id else None,
            "creation_date": creation_date
        }

        # Execute the parameterized query
        result = self.user_db.execute_query(checklist_like_feedback_query, params=data)
        return bool(result)
    
    def store_dislike_feedback(self: "DZChatHistoryHandler", 
        username:str,
        question: str,
        answer: str,
        feedback: str,
        feedback_category: str,
        feedback_details: str,
        rating: int,
        correct_response:str
    ) -> bool:
        """
        Stores 'dislike' feedback for a given question and answer.

        Args:
            question (str): The question text.
            answer (str): The answer text or a JSON object.
            feedback (str): The feedback message.
            feedback_category (str): Category of the feedback.
            feedback_details (str): Additional feedback details.
            rating (int): Rating provided with the feedback.

        Returns:
            bool: True if feedback was stored successfully, False otherwise.
        """
        try:
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            is_answer_returned = bool(answer)
            answer_json = json.dumps(answer) if isinstance(answer, (dict, list)) else answer
            # Data dictionary
            data = {
                "username": username,
                "question": question,
                "answer": answer_json,
                "is_answer_returned": is_answer_returned,
                "feedback": feedback,
                "feedback_category": feedback_category,
                "feedback_details": feedback_details,
                "rating": rating,
                "correct_response": correct_response,
                "creation_date": creation_date
            }

            # Execute the query with parameters
            result = self.user_db.execute_query(store_dislike_feedback_query, data)
            return bool(result)
        except Exception:
            logger.info("Error in store_dislike_feedback")
            return False
    def store_checklist_dislike_feedback(self,doc_id,username, question, section, 
                        recommended_checklist_point,recommended_audit_steps, feedback, feedback_category, correct_response,feedback_details, rating,checklist_id,audit_steps_id):
        
        creation_date = datetime.now(timezone("Asia/Kolkata"))
        
        if recommended_checklist_point is not None and checklist_id is not None:
            # Replace single quote with two single quotes to escape it
            recommended_checklist_point = recommended_checklist_point.replace("'", "''")
            checklist_id = checklist_id.replace("'", "''")
            

        if recommended_audit_steps is not None and audit_steps_id is not None:
            # Replace single quote with two single quotes to escape it
            recommended_audit_steps = recommended_audit_steps.replace("'", "''")
            audit_steps_id = audit_steps_id.replace("'", "''")
        
        if correct_response:
            correct_response = correct_response.replace("'", "''")
            
        data = {
        "doc_id": doc_id,
        "username": username,
        "question": question,
        "section": section.replace("'", "''"),
        "recommended_checklist_point": recommended_checklist_point.replace("'", "''") if recommended_checklist_point else None,
        "recommended_audit_steps": recommended_audit_steps.replace("'", "''") if recommended_audit_steps else None,
        "feedback": feedback,
        "feedback_category": feedback_category,
        "correct_response": correct_response.replace("'", "''") if correct_response else None,
        "feedback_details": feedback_details.replace("'", "''"),
        "rating": rating,
        "checklist_id": checklist_id.replace("'", "''") if checklist_id else None,
        "audit_steps_id": audit_steps_id.replace("'", "''") if audit_steps_id else None,
        "creation_date": creation_date
        }

        # Execute the parameterized query
        result = self.user_db.execute_query(checklist_dislike_feedback_query, params=data)
        return bool(result)
        


        
    def set_mode_in_session(self, chat_id: str, chatname: str, username: str) -> dict:
        """
        Retrieves and sets the mode, QA context, and document ID for a session from the database.

        This method constructs a query using the provided chat details, executes it via the database manager, 
        and extracts relevant values (`mode`, `qa_context`, and `doc_id`) from the result. These values are 
        then returned in a dictionary for further processing.

        Args:
            self: The instance of the class containing the database manager.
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
            logger.info(result)
            
            if result and len(result) > 0:
                result_dict = {
                    "mode": result[0][0],        # mode value from the first row
                    "qa_context": result[0][1],  # qa_context value from the first row
                    "doc_id": result[0][2]       # doc_id value from the first row
                }
                return result_dict
            return {"mode": None, "qa_context": None, "doc_id": None}
        except Exception:
            logger.info("Error in set_mode_in_session")
            return {"mode": None, "qa_context": None, "doc_id": None}

    
    def show_checklist_feedbacks(self: "DZChatHistoryHandler", username: str, doc_id: str) -> list[dict]:
        """
        Fetch feedback for a checklist associated with a specific document and user.

        Args:
            username (str): The username of the user requesting feedback.
            doc_id (str): The document ID for which feedback is being retrieved.

        Returns:
            list[dict]: A list of feedback entries as dictionaries.

        Raises:
            ValueError: If the query execution fails or an unexpected error occurs.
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
                checklist_feedbacks = [r._asdict() for r in result]
                return checklist_feedbacks
            return []
        except Exception:
            logger.info("Error in show_checklist_feedbacks")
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

        Raises:
            ValueError: If the query execution fails or an unexpected error occurs.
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
                checklist_feedbacks = [r._asdict() for r in result]
                return checklist_feedbacks
            return []
        except Exception:
            logger.info("Error in show_checklist_point_feedbacks")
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

        Raises:
            ValueError: If the query execution fails or an unexpected error occurs.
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
                checklist_feedbacks = [r._asdict() for r in result]
                return checklist_feedbacks
            return []
        except Exception:
            logger.info("Error in show_audit_steps_feedbacks")
            return []