from backend.non_functional_block.chat_history.llm_core_chat_history_manager_handler import DZChatHistoryHandler
import json
from flask import request, jsonify


class DZChatHistory:
    def __init__(self, cfg, app, session):
        self.session=session
        self.app=app
        self.chat_handler = DZChatHistoryHandler(cfg=cfg)
        self.register_routes()


    def register_routes(self):
        """
        Register routes for the Flask application.

        Args:
            None

        Returns:
            None
        """
        try:
            # self.app.add_url_rule("/get_chatnames", 'get_chatnames',self.get_chats_for_user, methods=['GET'])
            # self.app.add_url_rule("/get_messages", 'get_messages',self.get_specific_chats, methods=['GET'])
            # self.app.add_url_rule("/delete_chat", 'delete_chat',self.delete_chat, methods=['POST'])
            # self.app.add_url_rule("/save_chat", 'save_chat',self.save_chat, methods=['POST'])
            # self.app.add_url_rule("/get_chatnames_api", 'get_chatnames_api',self.set_chatnames, methods=['POST'])
            self.app.route("/get_chatnames", methods=['GET'])(self.get_chats_for_user)
            self.app.route("/get_messages", methods=['GET'])(self.get_specific_chats)
            self.app.route("/delete_chat", methods=['POST'])(self.delete_chat, )
            self.app.route("/save_chat", methods=['POST'])(self.save_chat)
            self.app.route("/get_chatnames_api", methods=['POST'])(self.set_chatnames)
        except Exception as e:
            print(f"Error occurred while registering routes: {e}")


    def save_chat_method(self, username, data):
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
                       
                is_answer_returned = is_answer_returned

                existing_messages["chat"] += new_messages["chat"]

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

                question_list = [
                    msg["text"] for msg in data["chat"] if msg.get("isUser") and isinstance(msg.get("text"), str)
                ]

                answer_returned_list = [
                    message["text"]["props"]["children"][0]["props"]["dangerouslySetInnerHTML"]["__html"]
                    for message in data["chat"][1:]
                    if isinstance(message.get("text"), dict)
                ]
                answer_list = answer_returned_list

                is_answer_returned = True if answer else False

                user_feedback_incorrect_flag = False
                user_feedback_irrelevant_flag = False

                self.chat_handler.create_chat(username, message, chatname, question_list, answer_list, is_answer_returned,
                                              user_feedback_incorrect_flag, user_feedback_irrelevant_flag)
                return json.dumps({"message": "Chat saved successfully"}), 200  # Return the desired format
                
        except Exception as e:
            print(e)
            return json.dumps({"error": "Invalid JSON format or failed to process the request"}), 400
    
    


#---------------------------------------

    def delete_chat(self):
        """
        Deletes chat history for a user.

        Returns:
            Response: JSON response indicating the result of the operation.
        """
        try:
            username= self.session.get('profile', {}).get('email')
            data = request.get_json(force =True)
            print("data...",data)
            chat_name = data.get("chatname")
            chat_id = data.get("chatid")
            return jsonify(self.chat_handler.delete_chat(chat_id, chat_name,username))
        except Exception as e:
            return jsonify({"asstresponse": f"An error occurred: {e}"})
    
    def save_chat(self):
        """
        Saves chat history for a user.

        Returns:
            Response: JSON response indicating the result of the operation.
        """
        try:
            username= self.session.get('profile', {}).get('email')
            data = request.get_json(force=True)
            return self.save_chat_method(username,data)
        except Exception as e:
            return jsonify({"asstresponse": f"An error occurred: {e}"})

    def get_chats_for_user(self):
        """
        Retrieves chat history for a user.

        Returns:
            Response: JSON response containing the chat history for the user.
        """
        try:
            username = self.session.get('profile', {}).get('email')
            result = self.chat_handler.get_chats_for_user(username)
            return jsonify(result)
        except Exception as e:
            return jsonify({"asstresponse": f"An error occurred: {e}"})
    
    def get_specific_chats(self):
        """
        Retrieves specific chats for a user.

        Returns:
            Response: JSON response containing specific chats for the user.
        """
        try:

            username = self.session.get('profile', {}).get('email')
            chatname = self.session.get("chatname")
            chat_id = self.session.get("chatid")
            return (self.chat_handler.get_specific_chats(username, chat_id, chatname))
        except Exception as e:
            return jsonify({"asstresponse": f"An error occurred: {e}"})
    
    def set_chatnames(self): 
        """
        Sets chat names.

        Returns:
            Response: JSON response indicating the result of the operation.
        """  
        try:
            data = request.get_json()
            chat_name = data.get("chatName")
            chat_id = data.get("chatId")

            self.session["chatname"] = chat_name
            self.session["chatid"] = chat_id
            return {"message": "Chat name received and session variable set successfully"}, 200
        except Exception as e:
            return jsonify({"asstresponse": f"An error occurred: {e}"})   
