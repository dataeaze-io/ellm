"""chat history handler module."""

import json
import ast
import urllib.parse
from datetime import datetime
from typing import Union,Dict

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf
from pytz import timezone
from sqlalchemy import text


chat_id_query = """SELECT MAX(chat_id) FROM chat_history; """
chat_update_query = """
                        UPDATE chat_history
                        SET message = '{message}', update_date = '{update_date}'
                        WHERE chat_id = {chat_id};
                    """
chat_update_query_new = """
   UPDATE chat_history
SET message = message || '{"additional_message": "None"}',
    update_date = '2024-11-29 16:32:18.847026+05:30'
WHERE chat_id = 17;

"""


delete_message_query = """DELETE FROM chat_history WHERE chat_id = {chat_id}
        AND chatname = '{chat_name}' AND username = '{username}';"""
get_chat_query = """SELECT message FROM chat_history WHERE
        chat_id = {chat_id} AND chatname = '{chatname}' AND username = '{username}';"""
get_chat_for_user_query = """SELECT chat_id, chatname FROM
        chat_history WHERE username = '{username}' ORDER BY chat_id DESC;"""


store_like_feedback_query = """
            INSERT INTO like_feedback 
            (username,question, answer, is_answer_returned, feedback, feedback_details, creation_date)
            VALUES ('{username}','{question}', '{answer}', {is_answer_returned}, '{feedback}', '{feedback_details}', '{creation_date}');
        """

store_dislike_feedback_query = """
    INSERT INTO dislike_feedback (username,question, answer, is_answer_returned, feedback, feedback_category, feedback_details, rating, correct_response, creation_date)
    VALUES ('{username}','{question}', '{answer}'::json, {is_answer_returned}, '{feedback}', '{feedback_category}', '{feedback_details}', {rating}, '{correct_response}', '{creation_date}');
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
            '{doc_id}',
            '{username}',
            '{question}',
            '{section}',
            '{recommended_checklist_point}',
            '{recommended_audit_steps}',
            '{feedback}',
            '{feedback_details}',
            '{checklist_id}',
            '{audit_steps_id}',
            '{creation_date}'
        )
        """
checklist_dislike_feedback_query  = """INSERT INTO checklist_dislike_feedback (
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
    '{doc_id}',
    '{username}',
    '{question}',
    '{section}',
    '{recommended_checklist_point}',
    '{recommended_audit_steps}',
    '{feedback}',
    '{feedback_category}',
    '{correct_response}',
    '{feedback_details}',
    {rating},
    '{checklist_id}',
    '{audit_steps_id}',
    '{creation_date}'
);
"""
    
class DZChatHistoryHandler:
    """Handler for DZChatHistoryHandler."""

    def __init__(self: "DZChatHistoryHandler", cfg: Dynaconf) -> None:
        """Initialize an instance of DZChatHistoryHandler.

        Parameters
        ----------
        cfg : Dynaconf
            The configuration object containing RDBMS settings.

        """
        rdbms_name = cfg["RDBMS.USER"]["RDBMS_NAME"]
        username = cfg["RDBMS.USER"]["USERNAME"]
        password = cfg["RDBMS_PASSWORD"]["USER_PASSWORD"]
        host = cfg["RDBMS.USER"]["HOST"]
        database_name = cfg["RDBMS.USER"]["DATABASE_NAME"]
        encoded_password = urllib.parse.quote_plus(password)
        self.RDBMS_USER_MANAGEMENT_URL = f"{rdbms_name}://{username}:{encoded_password}@{host}"
        self.RDBMS_USER_MANAGEMENT_DB = database_name

        self.db_manager = DZStateDBManager(self.RDBMS_USER_MANAGEMENT_URL,
                                           self.RDBMS_USER_MANAGEMENT_DB)

    def create_chat(self: "DZChatHistoryHandler",
                username: str,
                message: Union[str, Dict],
                chatname: str) -> int:
        """
        Create a new chat entry in the database.
        
        Args:
            username: The username of the chat creator
            message: Either a string message or a dictionary containing message data
            chatname: Name of the chat
            
        Returns:
            int: The chat_id of the created chat entry
            
        Raises:
            ValueError: If chatname is None or if message serialization fails
        """
        if not chatname:
            raise ValueError("Chat name cannot be None")

        try:
            # Handle both string and dictionary message types
            if isinstance(message, dict):
                message_json = json.dumps(message)
            else:
                # If it's a string, escape single quotes and convert to JSON
                escaped_message = str(message).replace("'", "''")
                message_json = json.dumps(escaped_message)
            
            # Escape single quotes in chatname for SQL safety
            chatname_formatted = chatname.replace("'", "''")
            
            # Get current timestamp in IST
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            # Format the query with escaped values
            query = save_chat_new_query.format(
                username=username,
                chatname=chatname_formatted,
                message=message_json,  # Escape JSON string for SQL
                creation_date=creation_date,
                update_date=creation_date
            )
            
            result = self.db_manager.execute_query(query)
            return result

        except (TypeError, ValueError) :
            raise ValueError("Failed to process message data")
        except Exception:
            raise Exception("Failed to create chat")
     
    def update_chat(self: "DZChatHistoryHandler",
                    chat_id: int,
                    message: str) -> int:
        """Update an existing chat record.

        Parameters
        ----------
        chat_id : int
            The ID of the chat to be updated.
        message : str
            The updated message content of the chat.

        Returns
        -------
        int:
            The updated chat_id.

        """
        try:
            update_date = datetime.now(timezone("Asia/Kolkata"))

            if isinstance(message, dict):
                message_json = json.dumps(message)
            else:
                # If it's a string, escape single quotes and convert to JSON
                escaped_message = str(message).replace("'", "''")
                message_json = json.dumps(escaped_message)
            print("message : ",message_json,flush=True)
            chat_meta_query = chat_update_query.format(message=message_json,
                                                     update_date=update_date,
                                                     chat_id=chat_id)
            result = self.db_manager.execute_query(chat_meta_query)
            print("result...",result,flush=True)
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
        delete_query = delete_message_query.format(chat_id = chat_id,
                                                    chat_name = chat_name,
                                                    username = username)
        self.db_manager.execute_query(delete_query)
        return {
        "message": f"Chat with chat_id {chat_id} \
        successfully deleted",
        "deleted_chat_id": chat_id,
        }

    def get_specific_chats(self, username: str, chat_id: int, chatname: str) -> dict:
        if not chatname:
            return {"error": "Chatname is missing in the session"}, 400

        # Escape single quotes for SQL safety
        chatname = chatname.replace("'", "''")
        query = get_chat_query.format(chat_id=chat_id, chatname=chatname, username=username)

        # Execute the query
        result_set = self.db_manager.execute_query(query)

        if not result_set:
            return {"error": "No results found"}, 404

        try:
            serializable_results = []
            for row in result_set:
                if isinstance(row[0], str):
                    try:
                        parsed_result = ast.literal_eval(row[0])  # Convert string to dict
                        serializable_results.append(parsed_result)
                    except (ValueError, SyntaxError) as e:
                        print(f"Error parsing row {row}: {e}")
                elif isinstance(row[0], dict):
                    serializable_results.append(row[0])
                else:
                    print(f"Unexpected row type: {type(row[0])} -> {row[0]}")

            # Debugging the parsed results

            if serializable_results:
                if isinstance(serializable_results, list) and len(serializable_results) == 1 and isinstance(serializable_results[0], list):
                    return serializable_results[0]
                else:
                    return serializable_results 
            else:
                return {"error": "No processable results"}, 404      
        except Exception:
            print("Unexpected error during result processing")
            return {"error": "Unexpected error during result processing"}, 500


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
            if chatname is None:
                return {"error": "Chatname is missing in the session"}, 400

            try:
                chatname = chatname.replace("'", "''")
                chat_id_result = self.db_manager.execute_query(chat_id_query)
                if chat_id_result:
                        chat_id = chat_id_result[0][0]
                query = get_chat_query.format(chat_id=chat_id,
                        chatname=chatname, username=username)
                # Execute the query
                result_set = self.db_manager.execute_query(query)
                if not result_set:
                    return {"error": "No results found"}, 404

                try:
                    serializable_results = []
                    for row in result_set:
                        if isinstance(row[0], str):
                            try:
                                parsed_result = ast.literal_eval(row[0])  # Convert string to dict
                                serializable_results.append(parsed_result)
                            except (ValueError, SyntaxError) as e:
                                print(f"Error parsing row {row}: {e}")
                        elif isinstance(row[0], dict):
                            serializable_results.append(row[0])
                        else:
                            print(f"Unexpected row type: {type(row[0])} -> {row[0]}")

                    # Debugging the parsed results
                    print(f"Parsed results: {serializable_results}",flush=True)

                    if serializable_results:
                        if isinstance(serializable_results, list) and len(serializable_results) == 1 and isinstance(serializable_results[0], list):
                            return serializable_results[0]
                        else:
                            return serializable_results 
                    else:
                        return {"error": "No processable results"}, 404  
                except Exception:
                    print("Unexpected error during result processing")
                    return {"error in get chat"}, 500
            except KeyError:
                return {"error  in get chat"}, 500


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
            # Format the query string with the username
            query = get_chat_for_user_query.format(username=username)
            # Execute the query to retrieve the result_set
            result_set = self.db_manager.execute_query(query)

            # Check if result_set is empty
            if not result_set:
                return {"error": "No chats found for the specified user"}

            # Convert the result_set into a list of dictionaries with "id" and "name"
            chat_list = [{"id": chat[0], "name": chat[1]} for chat in result_set]

            # Return the result as a dictionary with a key "chats"
            return {"chats": chat_list}

        except KeyError as e:
            return {"error": f"Failed to get chat: {e!s}"}
    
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
            
            # Format the query with provided data
            chat_questions_query = store_like_feedback_query.format(
                username=username,
                question=question,
                answer=answer_json,
                is_answer_returned=is_answer_returned,
                feedback=feedback,
                feedback_details=feedback_details,
                creation_date=creation_date,
            )
            
            # Execute the query and return the result
            result = self.db_manager.execute_query(chat_questions_query)
            return bool(result)
        except Exception:
            print(f"Error in store_like_feedback", flush=True)
            return False
    
    def store_checklist_like_feedback(
        self:"DZChatHistoryHandler",
        doc_id: str,
        username: str,
        question: str,
        section: str,
        recommended_checklist_point: str,
        recommended_audit_steps: str,
        feedback: str,
        feedback_details: str,
        checklist_id: str,
        audit_steps_id: str
    ) -> bool:
        """
        Stores user feedback for checklist like in the database.

        Args:
            doc_id (str): Document ID associated with the feedback.
            username (str): Username of the user providing feedback.
            question (str): Question being evaluated.
            section (str): Section to which the question belongs.
            recommended_checklist_point (str): Recommended checklist point provided by the system.
            recommended_audit_steps (str): Recommended audit steps provided by the system.
            feedback (str): Feedback text provided by the user.
            feedback_details (str): Detailed explanation of the feedback.
            checklist_id (str): ID of the checklist point being evaluated.
            audit_steps_id (str): ID of the audit steps being evaluated.

        Returns:
            bool: Returns True if the feedback is successfully stored, False otherwise.
        """
        
        try:
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            
            if recommended_checklist_point is not None and checklist_id is not None:
                # Replace single quote with two single quotes to escape it
                recommended_checklist_point = recommended_checklist_point.replace("'", "''")
                checklist_id = checklist_id.replace("'", "''")
                

            if recommended_audit_steps is not None and audit_steps_id is not None:
                # Replace single quote with two single quotes to escape it
                recommended_audit_steps = recommended_audit_steps.replace("'", "''")
                audit_steps_id = audit_steps_id.replace("'", "''")
                        
            query = checklist_like_feedback_query.format(
                doc_id=doc_id,
                username=username,
                question=question,
                section=section.replace("'", "''"),
                recommended_checklist_point=recommended_checklist_point,
                recommended_audit_steps=recommended_audit_steps,
                feedback=feedback,
                feedback_details=feedback_details.replace("'", "''"),
                checklist_id=checklist_id,
                audit_steps_id=audit_steps_id,
                creation_date=creation_date,
            )
            result = self.db_manager.execute_query(query)
            return bool(result)
        except Exception:
            print(f"Error in store checklist like_feedback", flush=True)
            return False
    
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
            
            # Format the query with provided data
            chat_questions_query = store_dislike_feedback_query.format(
                username=username,
                question=question,
                answer=answer_json,
                is_answer_returned=is_answer_returned,
                feedback=feedback,
                feedback_category=feedback_category,
                feedback_details=feedback_details,
                rating=rating,
                correct_response=correct_response,
                creation_date=creation_date,
            )
            # Execute the query and return the result
            result = self.db_manager.execute_query(chat_questions_query)
            return bool(result)
        except Exception:
            print(f"Error in store_dislike_feedback", flush=True)
            return False
    
    def store_checklist_dislike_feedback(
        self:"DZChatHistoryHandler",
        doc_id: str,
        username: str,
        question: str,
        section: str,
        recommended_checklist_point: str,
        recommended_audit_steps: str,
        feedback: str,
        feedback_category: str,
        correct_response: str,
        feedback_details: str,
        rating: int,
        checklist_id: str,
        audit_steps_id: str
    ) -> bool:
        """
        Stores user feedback for checklist dislike in the database.

        Args:
            doc_id (str): Document ID associated with the feedback.
            username (str): Username of the user providing feedback.
            question (str): Question being evaluated.
            section (str): Section to which the question belongs.
            recommended_checklist_point (str): Recommended checklist point provided by the system.
            recommended_audit_steps (str): Recommended audit steps provided by the system.
            feedback (str): Feedback text provided by the user.
            feedback_category (str): Category of the feedback (e.g., "Content", "Format").
            correct_response (str): Correct response suggested by the system or user.
            feedback_details (str): Detailed explanation of the feedback.
            rating (int): Rating given by the user (e.g., 1 to 5).
            checklist_id (str): ID of the checklist point being evaluated.
            audit_steps_id (str): ID of the audit steps being evaluated.

        Returns:
            bool: Returns True if the feedback is successfully stored, False otherwise.
        """
        
        try:
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            
            if recommended_checklist_point is not None and checklist_id is not None:
                # Replace single quote with two single quotes to escape it
                recommended_checklist_point = recommended_checklist_point.replace("'", "''")
                checklist_id = checklist_id.replace("'", "''")
                

            if recommended_audit_steps is not None and audit_steps_id is not None:
                # Replace single quote with two single quotes to escape it
                recommended_audit_steps = recommended_audit_steps.replace("'", "''")
                audit_steps_id = audit_steps_id.replace("'", "''")
                
            query = checklist_dislike_feedback_query.format(
                doc_id=doc_id,
                username=username,
                question=question,
                section=section.replace("'", "''"),
                recommended_checklist_point=recommended_checklist_point,
                recommended_audit_steps=recommended_audit_steps,
                feedback=feedback,
                feedback_category=feedback_category,
                correct_response=correct_response.replace("'", "''"),
                feedback_details=feedback_details.replace("'", "''"),
                rating=rating,
                checklist_id=checklist_id,
                audit_steps_id=audit_steps_id,
                creation_date=creation_date,
            )
            result = self.db_manager.execute_query(query)
            return bool(result)
        except Exception:
            print(f"Error in store checklist dislike feedback", flush=True)
            return False  





