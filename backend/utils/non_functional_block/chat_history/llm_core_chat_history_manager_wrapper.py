from utils.non_functional_block.chat_history.llm_core_chat_history_manager_handler import DZChatHistoryHandler
import json

class DZChatHistoryWrapper    :
    def __init__(self):
        self.chat_handler = DZChatHistoryHandler()

    def delete_chat(self, username,data):
        """
        Deletes a chat record along with associated questions and answers.

        Parameters:
        - username (str): The username associated with the chat.
        - data (dict): Dictionary containing chatname and chatid.

        Returns:
        - dict: A success message and the deleted chat_id.
        """
        chat_name = data.get("chatname")
        chat_id = data.get("chatid")
        # Call the delete_chat method from ChatHandler
        return self.chat_handler.delete_chat(chat_id, chat_name,username)
    
    def get_chats_for_user(self, username):
        """
        Retrieves a list of chats associated with a given username.

        Parameters:
        - username (str): The username for which chats are retrieved.

        Returns:
        - dict: A dictionary containing a list of chat names and IDs for the specified user.
        """
        try:
            return self.chat_handler.get_chats_for_user(username)
        
        except Exception as e:
            return ({"error": str(e)}), 500
        
    
    def get_specific_chats(self, username, session):
        """
        Retrieves specific chat messages based on chat_id, chatname, and username.

        Parameters:
        - username (str): The username associated with the chat.
        - session (dict): Dictionary containing chatname and chatid.

        Returns:
        - dict: A dictionary containing messages associated with the specified chat.
        """
        try:
            chatname = session.get("chatname")
            chat_id = session.get("chatid")
            return self.chat_handler.get_specific_chats(username, chat_id, chatname)

        except Exception as e:
            print(e)  # For debugging purposes
            return {"error": "Failed to process the request"}, 500
        
    def set_chatnames(self,session,data):
        """
        Sets chatname and chatid in the user's session.

        Parameters:
        - session (dict): The user's session.
        - data (dict): Dictionary containing chatName and chatId.

        Returns:
        - dict: A success message.
        """
        try:
            chat_name = data.get("chatName")
            chat_id = data.get("chatId")

            session["chatname"] = chat_name
            session["chatid"] = chat_id
            return {"message": "Chat name received and session variable set successfully"}, 200
        
        except Exception as e:
            print(e)
            return ({"error": "Failed to process the request"}), 500


    def save_chat(self, username, data):
        """
        Saves a chat record or updates an existing one in the database.

        Parameters:
        - username (str): The username associated with the chat.
        - data (dict): Dictionary containing chatId, messages, and chat details.

        Returns:
        - tuple: A tuple containing a response message and HTTP status code.
        """
        try:
            chat_id = data.get("chatId")
            # print(chat_id,"-----------------")
            # Call the save_chat method from ChatHandler
            chat = self.chat_handler.save_chat(chat_id, username)
            answer = ""
            question_list = []  # List to store questions
            answer_list = []

            # print("chat_id*******", chat_id)
            # print("chat : ",chat)
            if chat_id:
                print("Updating existing chat.")
               
                existing_messages = json.loads(chat[0][3].get('chat'))
                new_messages = data.get("messages",[]) # ---------------------------
                
                new_messages = {"chat": new_messages}
                is_answer_returned = False
              

                # for message_data in new_messages.get("chat", []):
                for message_data in new_messages.get('chat',[]):
                    text = message_data.get("text")
                    is_user_message = message_data.get("isUser", False)
                    
                    if is_user_message:
                        question_list.append(text)

                    elif isinstance(text, dict):
                        inner_html = text.get("props", {}).get("children", [])
                        for child in inner_html:
                            if isinstance(child, dict) and child.get("type") == "div":
                                answer_text = child.get("props", {}).get("dangerouslySetInnerHTML", {}).get("__html", "")
                                # print("HTML Content:", answer_text)
                                if answer_text:

                                # answer += f"{answer_text}"
                                    answer_list.append(answer_text)
                                is_answer_returned = True
                       

                # print("Question List:", question_list)
                # print("Answer List:", answer_list)
                is_answer_returned = is_answer_returned

                existing_messages["chat"] += new_messages["chat"]
                # existing_messages["chat"].extend(new_messages["chat"])
                # existing_messages.extend(new_messages["chat"])

                message = json.dumps(existing_messages,ensure_ascii=False)
                    # Ensure ASCII is False for non-ASCII characters
                user_feedback_irrelevant_flag = False
                user_feedback_incorrect_flag = False
                self.chat_handler.update_chat(chat_id, message, question_list, answer_list, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag)
                return ({"message": "Chat saved successfully"}), 200  # Return the desired format
            else:
                print("create------------")

                # Create a new chat record
                user_msg = data["chat"][0]["text"]
                words = user_msg.split(" ")
                chatname = " ".join(words[:5])
                message = json.dumps(data, ensure_ascii=False)  # Convert JSON object to string, Ensure ASCII is False for non-ASCII characters
                print("message..",message)
                # question = "; ".join([
                #     msg["text"] for msg in data["chat"] if msg.get("isUser") and isinstance(msg.get("text"), str)
                # ])
                question_list = [
                    msg["text"] for msg in data["chat"] if msg.get("isUser") and isinstance(msg.get("text"), str)
                ]
                # print("New chat record created with query_question:", question_list)

                answer_returned_list = [
                    message["text"]["props"]["children"][0]["props"]["dangerouslySetInnerHTML"]["__html"]
                    for message in data["chat"][1:]
                    if isinstance(message.get("text"), dict)
                ]
                # answer = ";".join(answer_returned_list)
                answer_list = answer_returned_list
                # print("answe...",answer_list)

                is_answer_returned = True if answer else False

                user_feedback_incorrect_flag = False
                user_feedback_irrelevant_flag = False

                self.chat_handler.create_chat(username, message, chatname, question_list, answer_list, is_answer_returned,
                                              user_feedback_incorrect_flag, user_feedback_irrelevant_flag)
                return json.dumps({"message": "Chat saved successfully"}), 200  # Return the desired format
                
        except Exception as e:
            print(e)
            return json.dumps({"error": "Invalid JSON format or failed to process the request"}), 400
    
    
    