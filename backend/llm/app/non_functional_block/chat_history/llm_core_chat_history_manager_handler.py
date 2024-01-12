from app.core.state_db_manager import StateDBManager
from datetime import datetime
import json

create_chat_master_query = """
            INSERT INTO chat_master (chatname, username, message, creation_date) 
            VALUES ('{chatname}', '{username}', '{message}', '{creation_date}');
        """
chat_id_query = """SELECT MAX(chat_id) FROM chat_master; """
chat_questions_master_query = """
                        INSERT INTO chat_question_master (chat_id, question, answer, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag, creation_date) 
                        VALUES ({chat_id}, '{question}', '{answer}', {is_answer_returned}, {user_feedback_incorrect_flag}, {user_feedback_irrelevant_flag}, '{creation_date}');
                    """
chat_update_query = """
                        UPDATE chat_master 
                        SET message = '{message}', update_date = '{update_date}'
                        WHERE chat_id = {chat_id};
                    """
save_chat_query ="SELECT * FROM chat_master WHERE chat_id = {chat_id} AND username = '{username}' LIMIT 1;"  
update_message_query ="UPDATE chat_question_master SET chat_id = NULL WHERE chat_id = {chat_id};"
delete_message_query = "DELETE FROM chat_master WHERE chat_id = {chat_id} AND chatname = '{chat_name}' AND username = '{username}';"
get_chat_query = "SELECT message FROM chat_master WHERE chat_id = {chat_id} AND chatname = '{chatname}' AND username = '{username}';"
get_chat_for_user_query ="SELECT chat_id, chatname FROM chat_master WHERE username = '{username}' ORDER BY chat_id DESC;"


          

class ChatHistoryHandler:
    def __init__(self):
        self.db_manager = StateDBManager('postgresql://postgres:postgresPass@35.192.113.126', 'bankereaze')

    def create_chat(self, username, message, chatname, question_list, answer_list, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag):
        # Format datetime objects to string
        creation_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        message_json = json.dumps({"chat": message})
        # Insert into chat_master table
        # chat_meta_query = """
        #     INSERT INTO chat_master (chatname, username, message, creation_date) 
        #     VALUES ('{chatname}', '{username}', '{message}', '{creation_date}');
        # """.format(chatname=chatname, username=username, message=message_json, creation_date=creation_date)
        chat_meta_query = create_chat_master_query.format(chatname=chatname, username=username, message=message_json, creation_date=creation_date)


        # Execute the chat_meta_query and commit the changes
        rows_inserted = self.db_manager.execute_query(chat_meta_query)
        print("rows_inserted-----",rows_inserted)

        # Check if rows_inserted contains data
        if rows_inserted is not None and rows_inserted > 0:
            # Get the last inserted chat_id
            # chat_id_query = """
            #     SELECT MAX(chat_id) FROM chat_master;
            # """
            
            chat_id_result = self.db_manager.execute_query(chat_id_query)
            print("chat_id_result",chat_id_result)

            if chat_id_result:
                chat_id = chat_id_result[0][0]
                
                for question,answer in zip(question_list,answer_list):
                    print("question is",question)
                    print("answer is",answer)

                    # Insert into chat_question_master table
                    # chat_questions_query = """
                    #     INSERT INTO chat_question_master (chat_id, question, answer, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag, creation_date) 
                    #     VALUES ({chat_id}, '{question}', '{answer}', {is_answer_returned}, {user_feedback_incorrect_flag}, {user_feedback_irrelevant_flag}, '{creation_date}');
                    # """.format(
                    #     chat_id=chat_id,
                    #     question=question,
                    #     answer=answer,
                    #     is_answer_returned=is_answer_returned,
                    #     user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                    #     user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
                    #     creation_date=creation_date
                    # )
                    chat_questions_query = chat_questions_master_query.format(
                        chat_id=chat_id,
                        question=question,
                        answer=answer,
                        is_answer_returned=is_answer_returned,
                        user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                        user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
                        creation_date=creation_date
                    )
                    print("chat_questions_query..",chat_questions_query)

                    # Execute the chat_questions_query and commit the changes
                    rows_inserted_question = self.db_manager.execute_query(chat_questions_query)

                    if rows_inserted_question is not None and rows_inserted_question> 0:
                        print(f"Inserted question '{question}' with chat_id={chat_id}.")

                return chat_id

        return("Failed to create chat, please check your query or data")
    
    
    def update_chat(self, chat_id, message, question_list, answer_list, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag):
        # Format datetime objects to string
        print("mesage",message)
        creation_date=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        update_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        message_json = json.dumps({"chat": message})
        # chat_meta_query = """
        #                 UPDATE chat_master 
        #                 SET message = '{message}', update_date = '{update_date}'
        #                 WHERE chat_id = {chat_id};
        #             """.format(message=message_json, update_date=update_date, chat_id=chat_id)
        chat_meta_query = chat_update_query.format(message=message_json, update_date=update_date, chat_id=chat_id)

        print("Chat meta query",chat_meta_query)

        # Execute the chat_meta_query and commit the changes
        rows_inserted = self.db_manager.execute_query(chat_meta_query)
        # self.db_manager.commit_changes()
        print("rows_inserted-----",rows_inserted)

        # Check if rows_inserted contains data
        if rows_inserted is not None and rows_inserted > 0:
            # Get the last inserted chat_id
            # chat_id_query = """
            #     SELECT MAX(chat_id) FROM chat_master;
            # """
            chat_id_result = self.db_manager.execute_query(chat_id_query)

            if chat_id_result:
                chat_id = chat_id_result[0][0]
                for question,answer in zip(question_list,answer_list):
                    print("question is",question)
                    print("answer is",answer)
                    
                    # Insert into chat_question_master table
                    # chat_questions_query = """
                    #     INSERT INTO chat_question_master (chat_id, question, answer, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag, creation_date) 
                    #     VALUES ({chat_id}, '{question}', '{answer}', {is_answer_returned}, {user_feedback_incorrect_flag}, {user_feedback_irrelevant_flag}, '{creation_date}');
                    # """.format(
                    #     chat_id=chat_id,
                    #     question=question,
                    #     answer=answer,
                    #     is_answer_returned=is_answer_returned,
                    #     user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                    #     user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
                    #     creation_date=creation_date
                    # )
                    chat_questions_query = chat_questions_master_query.format(
                        chat_id=chat_id,
                        question=question,
                        answer=answer,
                        is_answer_returned=is_answer_returned,
                        user_feedback_incorrect_flag=user_feedback_incorrect_flag,
                        user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
                        creation_date=creation_date
                    )

                    # Execute the chat_questions_query and commit the changes
                    rows_inserted_question = self.db_manager.execute_query(chat_questions_query)

                    if rows_inserted_question is not None and rows_inserted_question> 0:
                            print(f"Inserted question '{question}' with chat_id={chat_id}.")
                return chat_id

        return("Failed to create chat, please check your query or data")
            
    # def update_chat(self, chat_id, message, question, answer, is_answer_returned, user_feedback_incorrect_flag, user_feedback_irrelevant_flag):
    #     # Format datetime objects to string
    #     update_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    #     # Update chat_master table
    #     update_chat_query = """
    #         UPDATE chat_master 
    #         SET message = '{message}', update_date = '{update_date}'
    #         WHERE chat_id = {chat_id};
    #     """.format(chat_id=chat_id, message=message, update_date=update_date)

    #     # Execute the update_chat_query and commit the changes
    #     rows_updated_chat = self.db_manager.execute_query(update_chat_query)
    #     print("rows_updated_chat",rows_updated_chat)
    #     # self.db_manager.commit_changes()

    #     # Update chat_question_master table
    #     update_chat_question_query = """
    #         UPDATE chat_question_master 
    #         SET question = '{question}', answer = '{answer}', 
    #             is_answer_returned = {is_answer_returned},
    #             user_feedback_incorrect_flag = {user_feedback_incorrect_flag},
    #             user_feedback_irrelevant_flag = {user_feedback_irrelevant_flag},
    #             update_date = '{update_date}'
    #         WHERE chat_id = {chat_id};
    #     """.format(
    #         chat_id=chat_id, question=question, answer=answer,
    #         is_answer_returned=is_answer_returned,
    #         user_feedback_incorrect_flag=user_feedback_incorrect_flag,
    #         user_feedback_irrelevant_flag=user_feedback_irrelevant_flag,
    #         update_date=update_date
    #     )

    #     # Execute the update_chat_question_query and commit the changes
    #     rows_updated_question = self.db_manager.execute_query(update_chat_question_query)
    #     print("rows_updated_question",rows_updated_question)
    #     # self.db_manager.commit_changes()

    #     # Check if both tables were successfully updated
    #     if rows_updated_chat and rows_updated_question and rows_updated_chat > 0 and rows_updated_question > 0:
    #         return True
    #     else:
    #         print("Failed to update chat, please check your query or data")
    #         return False
    

        
    def save_chat(self, chat_id, username):
        if not username:
            return {"error": "User not logged in"}, 401

        if chat_id:
            # Update existing chat record
            # query = f"SELECT * FROM chat_master WHERE chat_id = {chat_id} AND username = '{username}' LIMIT 1"   
            query = save_chat_query.format(chat_id=chat_id,username=username)          
            chat = self.db_manager.execute_query(query)


            if chat:
                print(chat)
                return chat
            else:
                return {"message": "Chat not found"}

        return {"error": "Invalid request parameters"}, 400

                
    def delete_chat(self, chat_id, chat_name, username):
        try:
            if chat_name is None or chat_id is None or username is None:
                return {"error": "Invalid request parameters"}, 400

            # Update chat_id references to NULL in chat_question_master
            # update_query = f"UPDATE chat_question_master SET chat_id = NULL WHERE chat_id = {chat_id};"
            update_query = update_message_query.format(chat_id=chat_id)
            self.db_manager.execute_query(update_query)

            # Delete the record from chat_master
            # delete_query = f"DELETE FROM chat_master WHERE chat_id = {chat_id} AND chatname = '{chat_name}' AND username = '{username}';"
            delete_query = delete_message_query.format(chat_id = chat_id,chat_name = chat_name,username = username)
            self.db_manager.execute_query(delete_query)

            return chat_id
        except Exception as e:
            return f"Error deleting chat: {e}"
        

    def get_specific_chats(self, username, chat_id, chatname):
    
        
            if chatname is None:
                return {"error": "Chatname is missing in the session"}, 400

            try:
                # SQL query to retrieve messages based on chat_id
                # query = f"SELECT message FROM chat_master WHERE chat_id = {chat_id} AND chatname = '{chatname}' AND username = '{username}'"
                query = get_chat_query.format(chat_id=chat_id, chatname=chatname, username=username)
                # Execute the query
                result_set = self.db_manager.execute_query(query)
             

                # Check if the result_set is not empty
                if result_set:
                    print("rsult set",result_set)
                    # Decode the nested JSON strings and format the messages
                    messages = [json.loads((msg[0])['chat']) for msg in result_set]
                  
                    print("mesages are ******************************************",messages)
                    return {"messages": messages}
                else:
                    return {"messages": []}  # Return an empty list if result_set is empty
            except Exception as e:
                print(e)
                # Handle exceptions and close the session
                return {"error": str(e)}, 500
    
            
    def get_chats_for_user(self, username):
        try:
            # Ensure that a username is provided
            if username is None:
                return ({"error": "Username is missing in the query parameter"}), 400
            try:
                # SQL query to retrieve chat names and IDs for a given user
                # query = f"SELECT chat_id, chatname FROM chat_master WHERE username = '{username}' ORDER BY chat_id DESC;"
                
                query = get_chat_for_user_query.format(username=username)
                # Execute the query
                result_set = self.db_manager.execute_query(query)

                # Create response list of chat_name, chat_id pairs
                chat_list = [{"id": chat[0], "name": chat[1]} for chat in result_set]

                return ({"chats": chat_list})
            
            except Exception as e:
                print(e)
                # Handle exceptions
                return ({"error": str(e)}), 500

        except Exception as e:
            print(f"Error: {e}")
            return {"error": "Internal Server Error"}, 500


    
     
