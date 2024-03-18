from flask import request, jsonify
from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory
from backend.core.handler import command_handler,generator_handler,embedding_handler,\
                                            vectordb_handler,graphdb_handler, relationaldb_handler,\
                                            metadata_handler
from backend.functional_blocks.rag_handler import DZRAGHandler
from backend.core.agents import ChangesInsightTool, ReferenceInsightTool, SearchInsightTool, ListCircularsTool, SystemDateTool
from langchain.agents import initialize_agent, AgentType

# import pdb
import importlib
from backend.core.chatbot import DzChatBot

class DZCompliEazeChatBot(DzChatBot):
    """Class representing the chatbot functionality."""

    def __init__(self, config, session, app, meter) -> None:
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
        self.app = app
        self.session = session
        self.cfg = config
        self.meter = meter
        self.chat_history = DZChatHistory(cfg=self.cfg, app = app, session=self.session)
        self.generator = generator_handler(config=self.cfg)
        self.embedding_model = embedding_handler(config=self.cfg)
        self.vector_db = vectordb_handler(config=self.cfg,embedding = self.embedding_model)
        self.graph_db = graphdb_handler(config=self.cfg)
        self.rag = DZRAGHandler(cfg = self.cfg, vector_db = self.vector_db,generator = self.generator)
        self.text_db = relationaldb_handler(config = self.cfg)
        self.metadata_df = metadata_handler(config=self.cfg)
        self.register_routes() 
        

        self.register_commands(generator = self.generator, graph_db = self.graph_db, session=self.session, meter=self.meter, rag=self.rag, cfg=self.cfg, app=self.app, metadata_df=self.metadata_df, text_db=self.text_db)
        self.register_command_routes()  

        # Register all the tools to be used by the agent
        self.tools = [
            ChangesInsightTool(commands = self.commands, tsession=self.session, graph_db=self.graph_db, generator= self.generator),
            ReferenceInsightTool(commands = self.commands, tsession=self.session, graph_db=self.graph_db),
            SearchInsightTool(commands = self.commands, generator=self.generator, tsession=self.session, vector_db=self.vector_db, rag=self.rag, cfg=self.cfg, embedding_model=self.embedding_model, meter=self.meter, text_db = self.text_db),
            ListCircularsTool(metadata_df = self.metadata_df, commands=self.commands),
            SystemDateTool()
            ]
        
        # Initialize an agent
        self.agent_chain = None
        if self.cfg['AGENT']['ENABLED'].lower() == "true":
            self.agent_chain = initialize_agent(
                self.tools,
                self.generator,
                # self.llm,
                handle_parsing_errors=True,
                # max_iterations=5,
                agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
                return_intermediate_steps=True,
                verbose=True
                )
        # command_handler("changes", self.cfg, self.app)
            
        print("Chatbot initialized", flush=True)

    def register_commands(self, **kwargs):
        print("In chatbot ", kwargs, flush=True)
        self.commands = {
            "action" : command_handler("action", rule='/action', methods=['GET', 'POST'], **kwargs),
            "changes" : command_handler("changes", rule='/changes', methods=['GET', 'POST'], **kwargs),
            "chat" : command_handler("chat"),
            "checklist" : command_handler("checklist"),
            "compliance" : command_handler("compliance"),
            "help" : command_handler("help"),
            "info" : command_handler("info"),
            "new" : command_handler("new"),
            "references" : command_handler("references", rule='/references', methods=['GET', 'POST'], **kwargs),
            "search" : command_handler("search", rule='/search', methods=['GET', 'POST'], **kwargs),
            }
        # self.commands = {command: command_handler(command, graph_db = self.graph_db, generator = self.generator) for command in self.command_routes.keys()}
    
    def register_command_routes(self):
        self.command_routes = {
            "action":[ ],
            "changes":["explanation"],
            "chat":[ ],
            "checklist":[ ],
            "compliance":[ ],
            "help":[ ],
            "info":[ ],
            "new":[ ],
            "references":[ ],
            "search":[ ]
            }
        
        for command, routes in self.command_routes.items():
            if len(routes) > 0:
                for route_name in routes:
                    full_import_path = f"backend.command.{command}"
                    command_class = getattr(importlib.import_module(full_import_path), command.capitalize())
                    route = getattr(command_class(graph_db = self.graph_db, cfg = self.cfg, generator = self.generator), route_name)

                    self.app.add_url_rule(f"/{route_name}", f'{route_name}', route, methods=['GET', 'POST'])
                
    def register_routes(self):
        """
        Register routes for the Flask application.

        Args:
            None

        Returns:
            None
        """
        # self.app.add_url_rule("/get_response", 'get_response',self.get_response, methods=['GET', 'POST'])
        self.app.route("/get_response", methods=['GET', 'POST'])(self.get_response)
        # self.app.route("/complieaze1", methods=['GET', 'POST'])(self.get_response1)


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

        response = None
        user_input = request.json["user_input"]
        if user_input[0] == '/':
            user_input = user_input[1:].lower().split(" ")
            command = self.commands.get(user_input[0])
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
            response = jsonify({
                "content_type":"DzTextUiComponent",
                "content":{
                        "asstresponse": f"{text}",
                        }})
        else:
            # command = command_handler(self.session["mode"].capitalize())
            # response = command.run(user_input=user_input, generator=self.generator, session=self.session, vector_db=self.vector_db, cfg = self.cfg, rag = self.rag, embedding_model = self.embedding_model, meter=self.meter, text_db = self.text_db)
            if self.cfg['AGENT']['ENABLED'].lower() == "true":
                response = self.agent_chain(user_input)
                if response['intermediate_steps']:
                    for i in response['intermediate_steps']:
                        response = i[1]
                    # response = response['intermediate_steps'][0][1]
                print("Response Intermediate Steps:", response,flush=True)
                
            else:
                command = command_handler(self.session["mode"].capitalize())
                response = command.run(user_input=user_input, generator=self.generator, session=self.session, vector_db=self.vector_db, cfg = self.cfg, rag = self.rag, embedding_model = self.embedding_model, meter=self.meter, text_db = self.text_db)

            # print(response["output"],"OUTPUT", flush=True)
            # print(response,"RESPONSE", flush=True)
            # print(response['intermediate_steps'])
            # print(response)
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
