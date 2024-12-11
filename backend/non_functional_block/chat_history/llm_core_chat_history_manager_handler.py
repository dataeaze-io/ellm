"""chat history handler module."""

import json
import urllib.parse
from datetime import datetime
from typing import Mapping

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf
from pytz import timezone
from sqlalchemy import text

create_chat_master_query = """
        INSERT INTO chat_master (chatname, username, message, creation_date)
        VALUES ('{chatname}', '{username}', '{message}', '{creation_date}');
    """
chat_id_query = """SELECT MAX(chat_id) FROM chat_master; """
chat_questions_master_query = """
                        INSERT INTO chat_question_master (chat_id, question,
                        answer, is_answer_returned, user_feedback_incorrect_flag,
                        user_feedback_irrelevant_flag, creation_date)
                        VALUES ({chat_id}, '{question}', '{answer}',
                        {is_answer_returned}, {user_feedback_incorrect_flag},
                        {user_feedback_irrelevant_flag}, '{creation_date}');
                    """
chat_update_query = """
                        UPDATE chat_master
                        SET message = '{message}', update_date = '{update_date}'
                        WHERE chat_id = {chat_id};
                    """
save_chat_query ="""SELECT * FROM chat_master WHERE
            chat_id = {chat_id} AND username = '{username}' LIMIT 1;"""
update_message_query ="""UPDATE chat_question_master SET
        chat_id = NULL WHERE chat_id = {chat_id};"""
delete_message_query = """DELETE FROM chat_master WHERE chat_id = {chat_id}
        AND chatname = '{chat_name}' AND username = '{username}';"""
get_chat_query = """SELECT message FROM chat_master WHERE
        chat_id = {chat_id} AND chatname = '{chatname}' AND username = '{username}';"""
get_chat_for_user_query ="""SELECT chat_id, chatname FROM
        chat_master WHERE username = '{username}' ORDER BY chat_id DESC;"""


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
                    message: str,
                    chatname: str,
                    question_list: list,
                    **kwargs: Mapping) -> int:
        """Create a new chat record.

        Parameters
        ----------
        username : str
            The username associated with the chat.
        chatname : str
            The name of the chat.
        message : str
            The updated message content of the chat.
        question_list : list
            List of questions associated with the chat.
        kwargs : dict
            Other optional keyword arguments such as 'is_answer_returned',
            'user_feedback_incorrect_flag', and 'user_feedback_irrelevant_flag,
            answer_list'.

        Returns
        -------
        int:
            The updated chat_id.

        Returns
        -------
        int:
            The chat_id of the newly created chat.

        """
        try:
            is_answer_returned = kwargs.get("is_answer_returned", False)
            user_feedback_incorrect_flag = (kwargs.get
            ("user_feedback_incorrect_flag ", False))
            user_feedback_irrelevant_flag = (kwargs.get
            ("user_feedback_irrelevant_flag", False))
            answer_list = kwargs.get("answer_list")
            creation_date = datetime.now(timezone("Asia/Kolkata"))
            chatname_formatted = chatname.replace("'", "''")

            message_json = json.dumps({"chat": message}).replace("'", "''")
            message_data = json.loads(message_json)
            chat_json_string = message_data.get("chat", "")

            chat_data = {}
            is_graph_present = False

            if isinstance(chat_json_string, str):
                chat_data = json.loads(chat_json_string)
                is_graph_present = any(
                    item.get("isGraph") for item in chat_data["chat"]
                    )
            if is_graph_present:
                # Filter out any dictionary that contains "isGraph": true
                filtered_data = {
                    "chat": [
                        item for item in chat_data["chat"]
                        if not item.get("isGraph")
                    ],
                }
                inner_json_string = json.dumps(filtered_data, ensure_ascii=False)
                # Convert the filtered data back to a JSON string
                result_json = json.dumps({"chat": inner_json_string},
                                         ensure_ascii=False, indent=4)
            else:
                # If "isGraph": true is not present, return the original JSON string
                result_json = message_json
            chat_meta_query = create_chat_master_query.format(
                chatname=chatname_formatted,
                username=username,
                message=result_json,
                creation_date=creation_date,
                )
            rows_inserted = self.db_manager.execute_query(chat_meta_query)
            if rows_inserted is not None and rows_inserted > 0:


                chat_id_result = self.db_manager.execute_query(chat_id_query)
                if chat_id_result:
                    chat_id = chat_id_result[0][0]

                    for question,answer in zip(question_list,answer_list):
                        questions = question.replace("'", "''")
                        answers = answer.replace("'", "''")

                        chat_questions_query = chat_questions_master_query.format(
                            chat_id=chat_id,
                            question=questions,
                            answer=answers,
                            is_answer_returned=is_answer_returned,
                            user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                            user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
                            creation_date=creation_date,
                        )
                        self.db_manager.execute_query(chat_questions_query)
                    return chat_id
        except KeyError as e:
            return f"Failed to create chat, please check your query or data: {e!s}"

    def update_chat(self: "DZChatHistoryHandler",
                    chat_id: int,
                    message: str,
                    question_list: list,
                    answer_list: list,
                    **kwargs: Mapping) -> int:
        """Update an existing chat record.

        Parameters
        ----------
        chat_id : int
            The ID of the chat to be updated.
        message : str
            The updated message content of the chat.
        question_list : list
            List of questions associated with the chat.
        answer_list : list
            List of answers corresponding to the questions.
        kwargs : dict
            Other optional keyword arguments such as 'is_answer_returned',
            'user_feedback_incorrect_flag', and 'user_feedback_irrelevant_flag'.

        Returns
        -------
        int:
            The updated chat_id.

        """
        try:
            is_answer_returned = kwargs.get("is_answer_returned", False)
            user_feedback_incorrect_flag = (kwargs.get
            ("user_feedback_incorrect_flag ", False))
            user_feedback_irrelevant_flag = (kwargs.get
            ("user_feedback_irrelevant_flag", False))
            creation_date=datetime.now(timezone("Asia/Kolkata"))
            update_date = datetime.now(timezone("Asia/Kolkata"))

            message_json = json.dumps({"chat": message}).replace("'", "''")
            message_data = json.loads(message_json)
            chat_json_string = message_data.get("chat", "")

            chat_data = {}
            is_graph_present = False

            if isinstance(chat_json_string, str):
                chat_data = json.loads(chat_json_string)
                is_graph_present = any(
                    item.get("isGraph") for item in chat_data["chat"]
                    )

            if is_graph_present:
                # Filter out any dictionary that contains "isGraph": true
                filtered_data = {
                    "chat": [
                        item for item in chat_data["chat"]
                        if not item.get("isGraph")
                    ],
                }
                inner_json_string = json.dumps(filtered_data, ensure_ascii=False)
                # Convert the filtered data back to a JSON string
                result_json = json.dumps({"chat": inner_json_string},
                                         ensure_ascii=False, indent=4)
            else:
                result_json = message_json
            chat_meta_query = chat_update_query.format(message=result_json,
                                                    update_date=update_date,
                                                    chat_id=chat_id)
            rows_inserted = self.db_manager.execute_query(chat_meta_query)

            if rows_inserted is not None and rows_inserted > 0:

                chat_id_result = self.db_manager.execute_query(chat_id_query)

                if chat_id_result:
                    chat_id = chat_id_result[0][0]
                    for question,answer in zip(question_list,answer_list):
                        questions = question.replace("'", "''")
                        answers = answer.replace("'", "''")

                        chat_questions_query = chat_questions_master_query.format(
                            chat_id=chat_id,
                            question=questions,
                            answer=answers,
                            is_answer_returned=is_answer_returned,
                            user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                            user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
                            creation_date=creation_date,
                        )

                        # Execute the chat_questions_query and commit the changes
                        self.db_manager.execute_query(chat_questions_query)
                    return chat_id
        except KeyError as e:
            return f"Failed to update chat, please check your query or data: {e!s}"

    def save_chat(self: "DZChatHistoryHandler", chat_id: int, username: str) -> dict:
        """Save the chat.

        Parameters
        ----------
        chat_id : int
            The ID of the chat to be retrieved.
        username : str
            The username associated with the chat.

        Returns
        -------
        dict:
            The chat record.

        """
        try:
            if not username:
                return {"error": "User not found"}

            if chat_id:
                query = save_chat_query.format(chat_id=chat_id,username=username)
                chat = self.db_manager.execute_query(query)
                if chat:
                    return chat
        except KeyError as e:
            return {"error": f"Failed to save chat due to error: {e!s}"}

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
            if chat_name is None or chat_id is None or username is None:
                return {"error": "Invalid request parameters"}, 400

            update_query = update_message_query.format(chat_id=chat_id)
            self.db_manager.execute_query(update_query)


        except KeyError as e:
            return f"Error updating chat: {e}"
        else:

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


    def get_specific_chats(self: "DZChatHistoryHandler",
                           username: str,chat_id: int,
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
            query = get_chat_query.format(chat_id=chat_id,
                    chatname=chatname, username=username)
            # Execute the query
            result_set = self.db_manager.execute_query(query)
            # Check if the result_set is not empty
            if result_set:
                messages = [json.loads((msg[0])["chat"]) for msg in result_set]
                return {"messages": messages}
        except KeyError as e:
            return {"error": "KeyError: " + str(e)}, 500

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
                # Check if the result_set is not empty
                if result_set:
                    messages = [json.loads((msg[0])["chat"]) for msg in result_set]
                    return {"messages": messages}
            except KeyError as e:
                return {"error": str(e)}, 500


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
        try:
            # Ensure that a username is provided
            if username is None:
                return {"error": "Username not found"}

            try:
                query = get_chat_for_user_query.format(username=username)
                # Execute the query
                result_set = self.db_manager.execute_query(query)
                chat_list = [{"id": chat[0], "name": chat[1]} for chat in result_set]
            except KeyError as e:
                return {"error": str(e)}
            else:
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





