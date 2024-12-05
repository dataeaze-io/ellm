"""chat history handler module."""

import json
import ast
import urllib.parse
from datetime import datetime
from typing import Union,Dict

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf
from pytz import timezone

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


save_chat_new_query = """
            INSERT INTO chat_history (username, chatname, message, creation_date, update_date)
            VALUES ('{username}', '{chatname}', '{message}', '{creation_date}', '{update_date}')
            RETURNING chat_id;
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

        except Exception:
            # Catch and return any exception as an error
            return {"error": "Failed to get chats."}, 500