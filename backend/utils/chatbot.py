from flask import request, jsonify
import os
import pandas as pd
from backend.app_platform.RAG.rag_handler import DZRAGHandler
from backend.command.dz_command import DZCommandHandler
from backend.utils.non_functional_block.chat_history.llm_chat_history import DZChatHistory
from backend.app_platform.core.handler import generator_handler,embedding_handler,\
                                              vectordb_handler,graphdb_handler


class DZChatBot:
    """Class representing the chatbot functionality."""

    def __init__(self, config, session, app_instance) -> None:
        """
        Initialize the DZChatBot.

        Args:
            config (Dynaconf): Configuration object.
            session (dict): Session object.
            app_instance (Flask): Flask application instance.

        Returns:
            None
        """
        self.app = app_instance
        self.session = session
        self.cfg = config
        # try:
        self.chat_history = DZChatHistory(cfg=self.cfg, app=self.app, session=self.session)
        self.generator = generator_handler(config=self.cfg)
        self.embedding_model = embedding_handler(config=self.cfg)
        self.vector_db = vectordb_handler(config=self.cfg,embedding = self.embedding_model)
        self.graph_db = graphdb_handler(config=self.cfg)
        self.rag = DZRAGHandler(cfg = self.cfg, vector_db = self.vector_db,generator = self.generator)
        # except Exception as e:
        #     print(f"Error occurred during initialization: {e}")
            # Handle initialization error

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
            self.app.add_url_rule("/get_response", 'get_response',self.get_response, methods=['GET', 'POST'])
            # self.app.add_url_rule("/get_chatnames", 'get_chatnames',self.get_chats_for_user, methods=['GET'])
            # self.app.add_url_rule("/get_messages", 'get_messages',self.get_specific_chats, methods=['GET'])
            # self.app.add_url_rule("/delete_chat", 'delete_chat',self.delete_chat, methods=['POST'])
            # self.app.add_url_rule("/save_chat", 'save_chat',self.save_chat, methods=['POST'])
            # self.app.add_url_rule("/get_chatnames_api", 'get_chatnames_api',self.set_chatnames, methods=['POST'])
        except Exception as e:
            print(f"Error occurred while registering routes: {e}")
            # Handle route registration error

    def get_response(self):
        """
        Handles user input and returns appropriate responses.

        Returns:
            Response: JSON response containing the chatbot's response.
        """
        # try:
        if "history" not in self.session.keys():
            print("initialized history")
            self.session["history"] = []
        if "mode" not in self.session.keys():
            self.session["mode"] = "search"
        if "topic" not in self.session.keys():
            self.session["topic"] = "global"

        user_input = request.json["user_input"]
        print(f"current_path:{os.getcwd()}",flush=True)
        if user_input[0] == '/':
            command = DZCommandHandler(user_input[1:].capitalize())
            print(f"current_path1:{os.getcwd()}",flush=True)
            dirname = os.getcwd()
            filename = os.path.join(dirname, self.cfg['DATA']['CSV_PATH'])
            metadata_df = pd.read_csv(filename)
            response = command.run(user_input=user_input, generator=self.generator, session=self.session, vector_db=self.vector_db, cfg = self.cfg, rag = self.rag, graph_db = self.graph_db, metadata_df = metadata_df)

        elif user_input[0] == "@":
            text = self.get_topic_response(user_input=user_input)
            response = jsonify({"asstresponse": text})
        else:
            command = DZCommandHandler(self.session["mode"].capitalize())
            response = command.run(user_input=user_input, generator=self.generator, session=self.session, vector_db=self.vector_db, cfg = self.cfg, rag = self.rag, embedding_model = self.embedding_model)
        return response
        # except Exception as e:
        #     return jsonify({"asstresponse": f"An error occurred: {e}"})

    def get_topic_response(self, user_input):
        """
        Returns responses based on the specified topic.

        Args:
            user_input: User input specifying the topic.

        Returns:
            str: Response text based on the specified topic.
        """
        try:
            if user_input == "@Accounting Standards":
                self.session['topic'] = 'Accounting Standards'
                tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
                return tex
            elif user_input == "@Asset Liability Management":
                self.session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability Management guidelines prescribed by RBI"
                return tex
            elif user_input == "@Financial statements":
                self.session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
                return tex
            elif user_input == "@Credit card":
                self.session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card guidelines prescribed by RBI"
                return tex
            else:
                self.session['topic'] = 'global'
                tex = "Now you can ask questions about any RBI guidelines"
                return tex
        except Exception as e:
            return f"An error occurred: {e}"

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
            return jsonify(self.chat_history.delete_chat(username,data))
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
            return self.chat_history.save_chat(username,data)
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
            return jsonify(self.chat_history.get_chats_for_user(username))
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
            return (self.chat_history.get_specific_chats(username,self.session))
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
            return self.chat_history.set_chatnames(self.session,data)
        except Exception as e:
            return jsonify({"asstresponse": f"An error occurred: {e}"})
