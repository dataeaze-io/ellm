"""Module for Chat Bot functionality."""

import importlib
from typing import Mapping

from dynaconf import Dynaconf
from flask import Flask, Response, jsonify, request, session
# from langchain_community.agent_toolkits import create_sql_agent
# from langchain_openai import ChatOpenAI
# from langchain.sql_database import SQLDatabase
from backend.core.handler import (
    command_handler
)
from backend.core.chatbot import DzChatBot
from backend.core.handler import command_handler
from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory


class DZSQLEazeChatBot(DzChatBot):
    """Class representing the chatbot functionality."""

    def __init__(
        self: "DZSQLEazeChatBot",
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
        

        # self.text_db = relationaldb_handler(
        #     text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
        #     rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
        #     username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
        #     password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
        #     host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
        #     port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
        #     database_name=str(config["RDBMS"]["TEXTDB"]["DATABASE_NAME"]),
        # )
        # self.text_db_isg = relationaldb_handler(
        #     text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
        #     rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
        #     username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
        #     password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
        #     host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
        #     port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
        #     database_name=str(config["RDBMS"]["TEXTDB"]["ISG_DATABASE_NAME"]),
        # )

        self.register_routes()

        self.register_commands(
            auth_handler=self.auth_handler,
            # generator=self.generator,
            # graph_db=self.graph_db,
            session=self.session,
            # meter=self.meter,
            # rag=self.rag,
            cfg=self.cfg,
            app=self.app,
            # metadata_df=self.metadata_df,
            # text_db=self.text_db,
        )
        self.register_command_routes()
    def register_commands(self: "DZSQLEazeChatBot", **kwargs: Mapping) -> None:
        """Register commands in the chatbot application.

        Args:
        ----
            self (DZSQLEazeChatBot): Instance of the chatbot.
            **kwargs (Mapping): Any other parameters.

        Returns:
        -------
            None
        """
        # self.commands = {
        #     "chat": command_handler("chat"),
        #     "help": command_handler("help"),
        #     "info": command_handler("info"),
        #     "sql": command_handler("sql"),
        # }


        self.commands = {
        "chat": command_handler("chat", rule="/chat", methods=["GET", "POST"], **kwargs),
        "help": command_handler("help", rule="/help", methods=["GET", "POST"], **kwargs),
        "info": command_handler("info", rule="/info", methods=["GET", "POST"], **kwargs),
        "sql": command_handler("sql", rule="/sql", methods=["GET", "POST"], **kwargs),
    }

    def register_command_routes(self: "DZSQLEazeChatBot") -> None:
        """Register routes for commands in the chatbot application.

        Parameters
        ----------
            self (DZSQLEazeChatBot): Instance of the chatbot.

        Returns
        -------
            None
        """
        self.command_routes = {
            "chat": [],
            "help": [],
            "info": [],
            "sql": [],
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
                            # graph_db=self.graph_db,
                            cfg=self.cfg,
                            generator=self.generator,
                            # text_db=self.text_db,
                        ),
                        route_name,
                    )

                    self.app.add_url_rule(
                        f"/{route_name}",
                        f"{route_name}",
                        route,
                        methods=["GET", "POST"],
                    )

    def register_routes(self: "DZSQLEazeChatBot") -> None:
        """Register routes for the Flask application.

        Args:
        ----
            None

        Returns:
        -------
            None

        """
        # self.app.route("/get_response", methods=["GET", "POST"])(
        #     self.get_response
        # )

        self.app.route("/get_response", methods=["GET", "POST"])(
            self.auth_handler.login_required(self.get_response)
            # self.get_response
        )
        # self.app.route("/pdf/<int:id>", methods=["GET"])(
        #     self.auth_handler.login_required(self.get_pdf)
        # )
        

    def get_response(self: "DZSQLEazeChatBot") -> jsonify:
        """Handle user input and returns appropriate responses.

        Returns
        -------
            Response: JSON response containing the chatbot's response.
        """
        if "history" not in self.session:
            self.session["history"] = []

        response = None

        try:
            user_input = request.json["user_input"]
        except Exception as e:
            return f"error getting user input: {str(e)}"

        # if user_input[0] == "/":
        #     user_input = user_input[1:].strip().split(" ")
        #     valid_commands = {
        #         "chat",
        #         "help",
        #         "info",
        #         "sql",
        #     }
        #     if user_input[0].lower() not in valid_commands:
        #         response = jsonify(
        #             {
        #                 "content_type": "DzTextUiComponent",
        #                 "content": {
        #                     "asstresponse": f"The {user_input[0]} command is invalid. Please enter a valid command from the provided list: [ /chat, /help, /info ].",
        #                 },
        #             }
        #         )
        #         return response
        #     command = self.commands.get(user_input[0].lower())
        #     response = command.run(
        #         user_input=user_input,
        #         session=self.session,
        #         cfg=self.cfg,
        #     )
        #
        # return response

            # Set default command to /sql if no command is specified
        if not user_input.startswith("/"):
            user_input = f"/sql {user_input}"

        user_input = user_input[1:].strip().split(" ")
        valid_commands = {
            "chat",
            "help",
            "info",
            "sql",
        }
        if user_input[0].lower() not in valid_commands:
            response = jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": f"The {user_input[0]} command is invalid. Please enter a valid command from the provided list: [ /chat, /help, /info, /sql ].",
                    },
                }
            )
            return response
        command = self.commands.get(user_input[0].lower())
        response = command.run(
            user_input=user_input,
            session=self.session,
            cfg=self.cfg,
        )

        return response
