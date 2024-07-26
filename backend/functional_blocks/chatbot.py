"""Module for Chat Bot functionality."""

import importlib
import pandas as pd
import io
from typing import Mapping
from datetime import datetime
from pytz import timezone
import numpy as np


from dynaconf import Dynaconf
from flask import Flask, Response, jsonify, request, session, send_file
from langchain.agents import AgentType, initialize_agent

from backend.core.chatbot import DzChatBot
from backend.core.handler import (
    command_handler,
    embedding_handler,
    generator_handler,
    graphdb_handler,
    metadata_handler,
    relationaldb_handler,
    vectordb_handler,
    workflow_handler,
)
from backend.functional_blocks.rag_handler import DZRAGHandler
from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory


class DZCompliEazeChatBot(DzChatBot):
    """Class representing the chatbot functionality."""

    def __init__(
        self: "DZCompliEazeChatBot",
        config: Dynaconf,
        session: session,
        app: Flask,
        meter: object,
        auth_handler: object,
    ) -> None:
        """Initialize the DZChatBot.

        Args:
        ----
            config (Dynaconf): Configuration object.
            session (session): Session object.
            app (Flask): Flask application instance.
            meter (object): Metering object.
            auth_handler (object): Authentication object.

        Returns:
        -------
            None

        """
        self.app = app
        self.session = session
        self.cfg = config
        self.meter = meter
        self.auth_handler = auth_handler
        self.chat_history = DZChatHistory(cfg=self.cfg, app=app, session=self.session)
        self.generator = generator_handler(config=self.cfg)
        self.embedding_model = embedding_handler(config=self.cfg)
        self.vector_db = vectordb_handler(
            config=self.cfg, embedding=self.embedding_model
        )
        self.graph_db = graphdb_handler(config=self.cfg)
        

        self.text_db = relationaldb_handler(config=self.cfg)
        # self.text_db_isg = relationaldb_handler(
        #     text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
        #     rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
        #     username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
        #     password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
        #     host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
        #     port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
        #     database_name=str(config["RDBMS"]["TEXTDB"]["ISG_DATABASE_NAME"]),
        # )
        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db
        )

        # self.rag_isg = DZRAGHandler(
        #     cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db_isg, graph_db=self.graph_db
        # )

        self.metadata_df = metadata_handler(config=self.cfg)
        self.register_routes()

        self.register_commands(
            auth_handler=self.auth_handler,
            generator=self.generator,
            graph_db=self.graph_db,
            session=self.session,
            meter=self.meter,
            rag=self.rag,
            cfg=self.cfg,
            app=self.app,
            metadata_df=self.metadata_df,
            text_db=self.text_db,
        )
        self.register_command_routes()

        # Register all the tools to be used by the agent
        # Initialize an agent
        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=self.commands,
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            metadata_df=self.metadata_df,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            meter=self.meter,
        )

    def register_commands(self: "DZCompliEazeChatBot", **kwargs: Mapping) -> None:
        """Register commands in the chatbot application.

        Args:
        ----
            self (DZCompliEazeChatBot): Instance of the chatbot.
            **kwargs (Mapping): Any other parameters.

        Returns:
        -------
            None

        """
        self.commands = {
            "action": command_handler(
                "action", rule="/action", methods=["GET", "POST"], **kwargs
            ),
            "changes": command_handler(
                "changes", rule="/changes", methods=["GET", "POST"], **kwargs
            ),
            "chat": command_handler("chat"),
            "checklist": command_handler("checklist"),
            "compliance": command_handler("compliance"),
            "help": command_handler("help"),
            "info": command_handler("info"),
            "new": command_handler("new"),
            "references": command_handler(
                "references", rule="/references", methods=["GET", "POST"], **kwargs
            ),
            "question": command_handler(
                "question", rule="/question", methods=["GET", "POST"], **kwargs
            ),
            "search": command_handler("search"),
            "circularqa": command_handler("circularqa"),
        }
        self.commands["circular"] = command_handler(
            "circular",
            rule="/circular",
            methods=["GET", "POST"],
            action=self.commands["action"],
            changes=self.commands["changes"],
            references=self.commands["references"],
            **kwargs,
        )

    def register_command_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for commands in the chatbot application.

        Parameters
        ----------
            self (DZCompliEazeChatBot): Instance of the chatbot.

        Returns
        -------
            None

        """
        self.command_routes = {
            "action": [],
            "changes": ["explanation"],
            "chat": [],
            "checklist": [],
            "compliance": [],
            "help": [],
            "info": [],
            "new": [],
            "references": [],
            "question": [],
            "search": [],
            "circularqa": [],
        }

        for command, routes in self.command_routes.items():
            if len(routes) > 0:
                for route_name in routes:
                    full_import_path = f"backend.command.{command}"
                    command_class = getattr(
                        importlib.import_module(full_import_path), command.capitalize()
                    )
                    route = getattr(
                        command_class(
                            graph_db=self.graph_db,
                            cfg=self.cfg,
                            generator=self.generator,
                            text_db=self.text_db,
                        ),
                        route_name,
                    )

                    self.app.add_url_rule(
                        f"/{route_name}",
                        f"{route_name}",
                        route,
                        methods=["GET", "POST"],
                    )

    def register_routes(self: "DZCompliEazeChatBot") -> None:
        """Register routes for the Flask application.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        self.app.route("/get_response", methods=["GET", "POST"])(
            self.auth_handler.login_required(self.get_response)
            # self.get_response
        )
        self.app.route("/pdf/<id>", methods=["GET"])(
            self.auth_handler.login_required(self.get_pdf)
            # self.get_pdf
        )
        self.app.route("/get_topic", methods=["POST"])(self.topic_list)
        self.app.route("/get_regulator")(self.get_regulator)


        self.app.route("/download_excel", methods=["POST"])(self.download_excel)
    
    def download_excel(self: "DZCompliEazeChatBot"):

        data = request.json["json_output"]
        all_data = []
        try:
            for result in data:
                chapter_name = result['chapter_name']
                for item in result['checklist']:
                    if 'steps_required' in item:
                        item['steps_required'] = '\n'.join([f"{i+1}. {step}" for i, step in enumerate(item['steps_required'])])
                    item['chapter_name'] = chapter_name  # Add the chapter name to each item
                    all_data.append(item)  # Append the item to the all_data list

            # Convert the combined data to a DataFrame
            df = pd.DataFrame(all_data)
            # Ensure the columns are in the desired order if present
            desired_order = ['chapter_name', 'short_title', 'action_item', 'steps_required']  # Add other columns as needed
            present_columns = [col for col in desired_order if col in df.columns]
            df = df[present_columns]

            output = io.BytesIO()

            # Write the DataFrame to the BytesIO object as an Excel file
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                df.to_excel(writer, index=False, sheet_name='Sheet1')
            # Return the output as a downloadable file
            output.seek(0)
            return send_file(output, download_name='checklist.xlsx', as_attachment=True)
        except Exception as e:
            print(e, flush=True)
            return jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content":{"asstresponse": "Something went wrong. Cant download the Excel."},
                        },
                        )

    def get_response(self: "DZCompliEazeChatBot") -> jsonify:
        """Handle user input and returns appropriate responses.

        Returns
        -------
            Response: JSON response containing the chatbot's response.

        """
        if "history" not in self.session:
            self.session["history"] = []
        if "mode" not in self.session:
            self.session["mode"] = "question"
        if "topic" not in self.session:
            self.session["topic"] = "global"
        if "topics" not in self.session:
            self.session["topics"] = None

        response = None
        
        try:
            if self.session is None:
                regulator = 'RBI'
            else:
                if "topics" not in self.session:
                    self.session["topics"] = None
                    regulator = 'RBI'
                else:      
                    regulator_list = self.session['topics']
                    print('session_changes:',regulator_list,flush=True)
                    # regulator_list = helper.generate_regulator_list(session_dict=session_dict)
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator = 'RBI'
                    else:
                        # self.regulator = regulator_list[0].upper()
                        if len(regulator_list) > 1:
                            regulator_list.sort()
                            regulator_list = [ i.lower() for i in regulator_list]
                            regulator = "_".join(regulator_list)
                        else:
                            regulator = regulator_list[0].lower()
            
            print("get_response_regulator:",regulator,flush=True)        
            self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator=regulator)
        
            self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db
        )
            
            self.agent_worflow = workflow_handler(
                config=self.cfg,
                commands=self.commands,
                generator=self.generator,
                vector_db=self.vector_db,
                graph_db=self.graph_db,
                text_db=self.text_db,
                metadata_df=self.metadata_df,
                session=self.session,
                rag=self.rag,
                cfg=self.cfg,
                embedding_model=self.embedding_model,
                meter=self.meter,
            )
        except Exception as e:
            return f"error getting in new session: {str(e)}"
        # print(request.args.get("view"), "VIEW", flush=True)
        # print(request.args.get("circular"), "CIRCULAR", flush=True)
        # if request.args.get("circular"):
        #     response = self.commands['circular'].run(context_document = request.args.get("circular"),context_date = request.args.get("date"),
        #         generator=self.generator,
        #         session=self.session,
        #         vector_db=self.vector_db,
        #         cfg = self.cfg,
        #         rag = self.rag,
        #         graph_db = self.graph_db,
        #         metadata_df = self.metadata_df,
        #         meter=self.meter,
        #         text_db = self.text_db,)
        #     print(response, flush=True)
        #     return response
        try:
            user_input = request.json["user_input"]
        except Exception as e:
            return f"error getting user input: {str(e)}"
        
        if user_input[0] == "/":
            # user_input = user_input[1:].lower().split(" ")
            user_input = user_input[1:].strip().split(" ")
            if user_input[0].lower() == "circular" and len(user_input) == 1:
                response = jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": f"The {user_input[0]} command is invalid.Please also provide the circular name after the command, such as: /circular DoR.REG/LIC.No.72/16.05.000/2023-24.",
                        },
                    }
                )
                return response
            valid_commands = {
                "action",
                "changes",
                "chat",
                "checklist",
                "compliance",
                "help",
                "info",
                "new",
                "references",
                "question",
                "search",
                "circular",
            }
            if user_input[0].lower() not in valid_commands:
                response = jsonify(
                    {
                        "content_type": "DzTextUiComponent",
                        "content": {
                            "asstresponse": f"The {user_input[0]} command is invalid. Please enter a valid command from the provided list: [ /compliance,  /help,  /info,  /new,  /question,  /search ].",
                        },
                    }
                )
                return response
            command = self.commands.get(user_input[0].lower())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                graph_db=self.graph_db,
                metadata_df=self.metadata_df,
                meter=self.meter,
                text_db=self.text_db,
                # rag_isg=self.rag_isg,
                embedding_model=self.embedding_model,
            )
        elif user_input[0] == "@":
            text = self.get_topic_response(user_input=user_input)
            response = jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": f"{text}",
                    },
                }
            )

        elif self.session["mode"] == "circularqa":
            command = command_handler(self.session["mode"].capitalize())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
                graph_db=self.graph_db,
            )

        elif self.cfg["AGENT"]["ENABLED"].lower() == "true":
            response = self.agent_worflow.execute(user_query=user_input)

        elif self.session["mode"] == "search":
            command = command_handler(self.session["mode"].capitalize())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
            )

        else:
            command = command_handler(self.session["mode"].capitalize())
            response = command.run(
                user_input=user_input,
                generator=self.generator,
                session=self.session,
                vector_db=self.vector_db,
                cfg=self.cfg,
                rag=self.rag,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
            )

        return response
    
    def get_regulator(self:"DZCompliEazeChatBot") -> dict:
        """Get database statistics and the used regulator."""
        try:
            if self.session is None:
                regulator = 'RBI'
                regulator_list = ['rbi']
                regulators = "', '".join(regulator_list)
            else:
                if "topics" not in self.session:
                    self.session["topics"] = None
                    regulator = 'RBI'
                    regulator_list = ['rbi']
                    regulators = "', '".join(regulator_list)
                else:      
                    regulator_list = self.session['topics']
                    print('session_changes:',regulator_list,flush=True)
                    # regulator_list = helper.generate_regulator_list(session_dict=session_dict)
                    if regulator_list is None or len(regulator_list) == 0 :
                        regulator = 'RBI'
                        regulator_list = ['rbi']
                        regulators = "', '".join(regulator_list)
                    else:
                        # regulator = regulator_list[0].upper()
                        if len(regulator_list) > 1:
                            regulator_list.sort()
                            regulator_list = [ i.lower() for i in regulator_list]
                            regulator = ",".join(regulator_list)
                            regulators = "', '".join(regulator_list)
                        else:
                            regulator = regulator_list[0]
                            # regulator_list = ['rbi']
                            regulator_list = [ i.lower() for i in regulator_list]
                            regulators = "', '".join(regulator_list)
                            
            results = self.text_db.execute_query(f"""SELECT DISTINCT d.meta->>'regulator_document_type' AS regulator_document_type
            FROM docmeta d
            WHERE d.meta->>'doc_type' = 'document' and regulator IN ('{regulators}');""")
            result_dict = {}
            list_of_doc_type=[]
            for i in results:
                list_of_doc_type.append(i['regulator_document_type'])
                
            for entry in list_of_doc_type:
                entry_query = f"""SELECT count(*) from docmeta d
            WHERE d.meta->>'regulator_document_type' = '{entry}' and regulator IN ('{regulators}');"""
                temp_results = self.text_db.execute_query(entry_query)
                count = temp_results[0]
                result_dict[entry] = count   
            latest_circular_query = f"""
                SELECT d.meta
                FROM docmeta d
                WHERE d.meta->>'table_circular_number' IS NOT NULL and regulator IN ('{regulators}');
            """
            latest_circular = self.text_db.execute_query(latest_circular_query)
            formatted_date = datetime.now(timezone("Asia/Kolkata")).date()
            dates_list = [d["meta"]["date"] for d in latest_circular]
            count_dates_list = ([datetime.strptime(i, "%d-%m-%Y").replace
                (tzinfo=timezone("Asia/Kolkata")).date() for i in dates_list])
            diff_dates = [int((formatted_date - i).days) for i in count_dates_list]
            index_date = np.argmin(diff_dates)
            result_dict['Latest Circular'] = latest_circular[index_date]["meta"]["table_circular_number"]
            result_dict['Latest Circular Date'] = latest_circular[index_date]["meta"]["date"]
            result_upper_dict = {k.title(): v for k, v in result_dict.items()}
            
            return jsonify({"regulator": regulator.upper(), "metadata": result_upper_dict})
        except KeyError as e:
            return jsonify({"error": str(e)})  
                   
        #     self.text_db = relationaldb_handler(config=self.cfg)
        #     mas_circular_query = """SELECT count(*) from docmeta d WHERE
        #     d.meta->>'regulator_document_type' = 'master_circular';"""
        #     mas_direction_query = """SELECT count(*) from docmeta d
        #     WHERE d.meta->>'regulator_document_type' = 'master_direction';"""
        #     circular_query = """SELECT count(*) from docmeta d WHERE
        #     d.meta->>'regulator_document_type' = 'circulars';"""
        #     latest_circular_query = """
        #         SELECT d.meta
        #         FROM docmeta d
        #         WHERE d.meta->>'table_circular_number' IS NOT NULL;
        #     """
        #     mas_circular = self.text_db.execute_query(mas_circular_query)
        #     mas_direction = self.text_db.execute_query(mas_direction_query)
        #     circular = self.text_db.execute_query(circular_query)
        #     latest_circular = self.text_db.execute_query(latest_circular_query)
        #     formatted_date = datetime.now(timezone("Asia/Kolkata")).date()
        #     dates_list = [d["meta"]["date"] for d in latest_circular]
        #     count_dates_list = ([datetime.strptime(i, "%d-%m-%Y").replace
        #         (tzinfo=timezone("Asia/Kolkata")).date() for i in dates_list])
        #     diff_dates = [int((formatted_date - i).days) for i in count_dates_list]
        #     index_date = np.argmin(diff_dates)
        #     db_metadata = {
        #         "Master Circulars" : mas_circular[0],
        #         "Master Directions" : mas_direction[0],
        #         "Circulars": circular[0],
        #         "Latest Circular": latest_circular[index_date]["meta"] \
        #         ["table_circular_number"],
        #         "Latest Circular Date": latest_circular[index_date]["meta"]["date"],
        #     }
        #     # Retrieve the value of REGULATOR key
        #     regulator = self.cfg.get("REGULATOR",
        #                              "REGULATOR value not found in the config file.")
        #     return jsonify({"regulator": regulator, "metadata": db_metadata})
        # except KeyError as e:
        #     return jsonify({"error": str(e)})

    def get_topic_response(self: "DZCompliEazeChatBot", user_input: str) -> str:
        """Return responses based on the specified topic.

        Args:
        ----
            user_input: User input specifying the topic.

        Returns:
        -------
            str: Response text based on the specified topic.

        """
        try:
            if user_input == "@Accounting Standards":
                self.session["topic"] = "Accounting Standards"
                tex = "Now you can ask your query about Accounting Standard \
                    guidelines prescribed by RBI"
            elif user_input == "@Asset Liability Management":
                self.session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability \
                    Management guidelines prescribed by RBI"
            elif user_input == "@Financial statements":
                self.session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Capital regulation \
                    guidelines prescribed by RBI"
            elif user_input == "@Credit card":
                self.session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card \
                    guidelines prescribed by RBI"
            elif user_input == "@global":
                self.session["topic"] = "global"
                tex = "Now you can ask questions about any RBI guidelines"
            else:
                self.session["topic"] = "global"
                tex = "Sorry still working on that topic!"

        except KeyError as e:
            return f"An error occurred: {e}"
        return tex

    def get_pdf(self, id):
        print(f"Requested pdf with id --> {id}")
        try:
            pdf_query = f"SELECT id,content FROM docdata where id = '{id}';"
            res = self.text_db.execute_query(pdf_query)
            pdf_content = res[0]["content"]
        except Exception:
            print(f"{id} not found")
            return (
                jsonify({"Sorry we do not have the requested pdf in our database"}),
                500,
            )
        pdf_bytes = bytes(pdf_content)
        pdf_response = Response(pdf_bytes, mimetype="application/pdf")
        print(pdf_response)
        return pdf_response
    
    def topic_list(self):
        data = request.json
        self.session["topics"] = data["regulators"]
        # self.session['topics'] = data
        regulator_list = self.session['topics']
        self.session["mode"] = "question"
        
        print("session_topic:",self.session['topics'],flush=True)
        
        if regulator_list is None or len(regulator_list) == 0:
            regulator_list = ['rbi']
            regulator = 'rbi'
            self.session["topics"] = ['rbi']
        elif len(regulator_list) > 1:
            regulator_list.sort()
            regulator_list = [ i.lower() for i in regulator_list]
            regulator = "_".join(regulator_list)
        else:
            regulator = regulator_list[0].lower()
            
        self.vector_db = vectordb_handler(self.cfg, self.embedding_model,regulator=regulator)
        
        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db
        )
        
        self.agent_worflow = workflow_handler(
            config=self.cfg,
            commands=self.commands,
            generator=self.generator,
            vector_db=self.vector_db,
            graph_db=self.graph_db,
            text_db=self.text_db,
            metadata_df=self.metadata_df,
            session=self.session,
            rag=self.rag,
            cfg=self.cfg,
            embedding_model=self.embedding_model,
            meter=self.meter,
        )
 

        return jsonify(message="session variable set")
    

    # def update_rag(self: "DZCompliEazeChatBot",vector_db) -> None:
    #     """Update the RAG.

    #     Args:
    #     ----
    #         self (DZCompliEazeChatBot): Instance of the chatbot.

    #     Returns:
    #     -------
    #         None

    #     """
    #     self.rag = DZRAGHandler(
    #         cfg=self.cfg, vector_db=vector_db, generator=self.generator)
    #     return self.rag
    
    # def update_workflow(self,vector_db,rag):
    #     self.agent_worflow = workflow_handler(
    #         config=self.cfg,
    #         commands=self.commands,
    #         generator=self.generator,
    #         vector_db=self.vector_db,
    #         graph_db=self.graph_db,
    #         text_db=self.text_db,
    #         metadata_df=self.metadata_df,
    #         session=self.session,
    #         rag=self.rag,
    #         cfg=self.cfg,
    #         embedding_model=self.embedding_model,
    #         meter=self.meter,
    #     )
 
