from flask import request, jsonify
import pandas as pd
from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory
from backend.core.handler import command_handler,generator_handler,embedding_handler,\
                                              vectordb_handler,graphdb_handler, relationaldb_handler
from backend.functional_blocks.rag_handler import DZRAGHandler
from backend.core.agents import ChangesInsightTool, ReferenceInsightTool, SearchInsightTool
from langchain.agents import initialize_agent, AgentType
from langchain.chat_models import ChatOpenAI

from backend.core.agents import ChangesInsightTool, ReferenceInsightTool, SearchInsightTool
from langchain.agents import initialize_agent, AgentType
from langchain.chat_models import ChatOpenAI
# import pdb

class DZChatBot:
    """Class representing the chatbot functionality."""

    def __init__(self, config, session, app_instance, meter) -> None:
        """
        Initialize the DZChatBot.

        Args:
            config (Dynaconf): Configuration object.
            session (dict): Session object.
            app_instance (Flask): Flask application instance.

        Returns:
            None
        """
        print("Initializing chatbot...", flush=True)
        self.app = app_instance
        self.session = session
        self.cfg = config
        self.meter = meter
        self.chat_history = DZChatHistory(cfg=self.cfg, app=self.app, session=self.session)
        self.embedding_model = embedding_handler(config=self.cfg)
        self.vector_db = vectordb_handler(config=self.cfg,embedding = self.embedding_model)
        self.graph_db = graphdb_handler(config=self.cfg)
        self.generator = generator_handler(config=self.cfg)
        self.rag = DZRAGHandler(cfg = self.cfg, vector_db = self.vector_db,generator = self.generator)
        self.text_db = relationaldb_handler(config = self.cfg)
        self.register_routes() 
        self.llm = ChatOpenAI(openai_api_key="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", model_name="gpt-4-turbo-preview", temperature=0.3)
        self.metadata_df = pd.read_csv(self.cfg['DATA']['GRAPH_METADATA_CSV_PATH'])
        self.tools = [ChangesInsightTool(app=self.app, tsession=self.session, graph_db=self.graph_db),
                      ReferenceInsightTool(app=self.app, tsession=self.session, graph_db=self.graph_db),
                      SearchInsightTool(app=self.app, generator=self.generator, tsession=self.session, vector_db=self.vector_db, rag=self.rag, cfg=self.cfg, embedding_model=self.embedding_model, meter=self.meter, text_db = self.text_db)]
        self.agent_chain = initialize_agent(self.tools,
                               self.llm,
                               agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
                               return_intermediate_steps=True,
                               verbose=True)
        # command_handler("changes", self.cfg, self.app)
        self.commands = {"action": command_handler("action", self.cfg, self.app),
                        #  "changes": command_handler("changes", self.cfg, self.app),
                         "chat": command_handler("chat", self.cfg, self.app),
                         "checklist": command_handler("checklist", self.cfg, self.app),
                         "compliance": command_handler("compliance", self.cfg, self.app),
                         "help": command_handler("help", self.cfg, self.app),
                         "info": command_handler("info", self.cfg, self.app),
                         "new": command_handler("new", self.cfg, self.app),
                         "references": command_handler("references", self.cfg, self.app),
                         "search": command_handler("search", self.cfg, self.app)}
                         
        print("Chatbot initialized", flush=True)

    def register_routes(self):
        """
        Register routes for the Flask application.

        Args:
            None

        Returns:
            None
        """
        self.app.add_url_rule("/get_response", 'get_response',self.get_response, methods=['GET', 'POST'])



    def get_response(self):
        """
        Handles user input and returns appropriate responses.

        Returns:
            Response: JSON response containing the chatbot's response.
        """
        
        if "history" not in self.session.keys():
            print("initialized history")
            self.session["history"] = []
        if "mode" not in self.session.keys():
            self.session["mode"] = "search"
        if "topic" not in self.session.keys():
            self.session["topic"] = "global"

        user_input = request.json["user_input"]
        if user_input[0] == '/':
            command = self.commands.get(user_input[1:].lower())
            # metadata_df = pd.read_csv(self.cfg['DATA']['GRAPH_METADATA_CSV_PATH'])
            response = command.run(
                user_input=user_input, 
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db, 
                cfg = self.cfg, 
                rag = self.rag, 
                graph_db = self.graph_db, 
                metadata_df = self.metadata_df,
                meter=self.meter, 
                text_db = self.text_db
                )
            # response = command.run(user_input=user_input, generator=self.generator, session=self.session, vector_db=self.vector_db, cfg = self.cfg, rag = self.rag, graph_db = self.graph_db, metadata_df = self.metadata_df,meter=self.meter)
        elif user_input[0] == "@":
            text = self.get_topic_response(user_input=user_input)
            response = jsonify({"asstresponse": text})
        else:
            # command = command_handler(self.session["mode"].capitalize())
            # response = command.run(user_input=user_input, generator=self.generator, session=self.session, vector_db=self.vector_db, cfg = self.cfg, rag = self.rag, embedding_model = self.embedding_model, meter=self.meter, text_db = self.text_db)
            response = self.agent_chain(user_input)
            # print(response["output"],"OUTPUT", flush=True)
            # print(response,"RESPONSE", flush=True)
            response = response['intermediate_steps'][0][1]
            print(response)
        return response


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

    # def delete_chat(self):
    #     """
    #     Deletes chat history for a user.

    #     Returns:
    #         Response: JSON response indicating the result of the operation.
    #     """
    #     try:
    #         username= self.session.get('profile', {}).get('email')
    #         data = request.get_json(force =True)
    #         print("data...",data)
    #         return jsonify(self.chat_history.delete_chat(username,data))
    #     except Exception as e:
    #         return jsonify({"asstresponse": f"An error occurred: {e}"})
    
    # def save_chat(self):
    #     """
    #     Saves chat history for a user.

    #     Returns:
    #         Response: JSON response indicating the result of the operation.
    #     """
    #     try:
    #         username= self.session.get('profile', {}).get('email')
    #         data = request.get_json(force=True)
    #         return self.chat_history.save_chat(username,data)
    #     except Exception as e:
    #         return jsonify({"asstresponse": f"An error occurred: {e}"})

    # def get_chats_for_user(self):
    #     """
    #     Retrieves chat history for a user.

    #     Returns:
    #         Response: JSON response containing the chat history for the user.
    #     """
    #     try:
    #         username = self.session.get('profile', {}).get('email')
    #         return jsonify(self.chat_history.get_chats_for_user(username))
    #     except Exception as e:
    #         return jsonify({"asstresponse": f"An error occurred: {e}"})
    
    # def get_specific_chats(self):
    #     """
    #     Retrieves specific chats for a user.

    #     Returns:
    #         Response: JSON response containing specific chats for the user.
    #     """
    #     try:
    #         username = self.session.get('profile', {}).get('email')
    #         return (self.chat_history.get_specific_chats(username,self.session))
    #     except Exception as e:
    #         return jsonify({"asstresponse": f"An error occurred: {e}"})
    
    # def set_chatnames(self): 
    #     """
    #     Sets chat names.

    #     Returns:
    #         Response: JSON response indicating the result of the operation.
    #     """  
    #     try:
    #         data = request.get_json()
    #         return self.chat_history.set_chatnames(self.session,data)
    #     except Exception as e:
    #         return jsonify({"asstresponse": f"An error occurred: {e}"})
