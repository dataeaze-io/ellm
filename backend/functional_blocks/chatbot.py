"""Module for Chat Bot functionality."""

import importlib
from typing import Mapping

from dynaconf import Dynaconf
from flask import Flask, Response, jsonify, request, session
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
)
from backend.functional_blocks.agents import (
    ActionsTool,
    ChangesInsightTool,
    ListCircularsTool,
    ReferenceInsightTool,
    SearchInsightTool,
    SystemDateTool,
    CircularInsightTool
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
        

        self.text_db = relationaldb_handler(
            text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
            rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
            username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
            password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
            host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
            port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
            database_name=str(config["RDBMS"]["TEXTDB"]["DATABASE_NAME"]),
        )
        self.text_db_isg = relationaldb_handler(
            text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
            rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
            username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
            password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
            host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
            port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
            database_name=str(config["RDBMS"]["TEXTDB"]["ISG_DATABASE_NAME"]),
        )
        self.rag = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db, graph_db=self.graph_db
        )

        self.rag_isg = DZRAGHandler(
            cfg=self.cfg, vector_db=self.vector_db, generator=self.generator, text_db=self.text_db_isg, graph_db=self.graph_db
        )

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
        self.tools = [
            ChangesInsightTool(
                commands=self.commands,
                tsession=self.session,
                graph_db=self.graph_db,
                generator=self.generator,
                text_db=self.text_db,
                cfg=self.cfg,
            ),
            ReferenceInsightTool(
                commands=self.commands,
                tsession=self.session,
                graph_db=self.graph_db,
                text_db=self.text_db,
                cfg=self.cfg,
            ),
            SearchInsightTool(
                commands=self.commands,
                generator=self.generator,
                tsession=self.session,
                vector_db=self.vector_db,
                rag=self.rag,
                cfg=self.cfg,
                embedding_model=self.embedding_model,
                meter=self.meter,
                text_db=self.text_db,
            ),
            ListCircularsTool(
                metadata_df=self.metadata_df,
                text_db=self.text_db,
                commands=self.commands,
            ),
            ActionsTool(
                commands=self.commands,
                tsession=self.session,
                text_db=self.text_db,
                metadata_df=self.metadata_df,
            ),
            CircularInsightTool(
                commands=self.commands,
                tsession=self.session,
                text_db=self.text_db,
                metadata_df=self.metadata_df,
                embedding_model=self.embedding_model,
            ),
            SystemDateTool(),
        ]

        # Initialize an agent
        self.agent_chain = None
        if self.cfg["AGENT"]["ENABLED"].lower() == "true":
            self.agent_chain = initialize_agent(
                self.tools,
                self.generator,
                handle_parsing_errors=True,
                agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
                return_intermediate_steps=True,
                max_iterations=2,
                verbose=True,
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
        )
        self.app.route("/pdf/<int:id>", methods=["GET"])(
            self.auth_handler.login_required(self.get_pdf)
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

        response = None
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
                rag_isg=self.rag_isg,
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
            )

        elif self.cfg["AGENT"]["ENABLED"].lower() == "true":
            prompt = f"""
            From the given tools make use of the correct tool to answer the user query.
            When using the search_insights tool, do not switch to another tool during iterations no matter what.

            user_input:
            {user_input}
            """
            response = self.agent_chain(prompt)
            print("agent response:", response, flush=True)
            if response["intermediate_steps"]:
                for i in response["intermediate_steps"]:
                    if isinstance(i[1], Response):
                        print(type(i[1]), flush=True)
                        response = i[1]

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
