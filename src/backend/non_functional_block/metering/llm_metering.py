"""llm meterimg route module."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from src.backend.non_functional_block.metering.llm_metering_manager_handler import (
    DZLLMMeteringManagerHandler,
)
from src.backend.non_functional_block.metering.tokens_counter import DZTokenCounter
from flask import Flask, jsonify, request, session
from pytz import timezone

if TYPE_CHECKING:
    from dynaconf import Dynaconf


class DZLLMMeteringManager:
    """Class for managing LLM metering."""

    def __init__(self: DZLLMMeteringManager, cfg: Dynaconf,
                 app: Flask,
                 session: session,
                 user_db:str) -> None:
        """Initialize an instance of LLMMeteringManager.

        Parameters
        ----------
        cfg : Dynaconf
            The configuration object.
        app : Any
            The Flask application.
        session : Any
            The session object.

        """
        self.session = session
        self.app = app
        self.cfg = cfg
        self.user_db=user_db
        self.GENERATOR_NAME = "gpt-3.5-turbo-16k"
        self.GENERATOR_API_KEY = cfg["ON_PREMISE"]["OPENAI_API_KEY"]
        self.token_counter = DZTokenCounter(model_name=self.GENERATOR_NAME,
                                            api_key=self.GENERATOR_API_KEY)
        self.metering = DZLLMMeteringManagerHandler(user_db=self.user_db,cfg=cfg)
        self.register_routes()

    def register_routes(self: DZLLMMeteringManager) -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/dz/assistant/metering/get_total_tokens_count_for_user",
                       methods=["GET"])(self.get_total_tokens_count_for_user)
        self.app.route("/dz/assistant/metering/get_tokens_count_for_user_in_timerange",
                       methods=["GET"])(self.get_tokens_count_for_user_in_timerange)


    def get_counts(self: DZLLMMeteringManager,
                   login_user_id: str,
                   timestamp:str) -> list:
        """Retrieve the counts for a user on a specific date.

        Parameters
        ----------
        login_user_id : str
            The unique identifier of the user.
        timestamp : str
            The date for which the counts are recorded.

        Returns
        -------
        List
            A list containing the counts of
            input tokens, output tokens, and questions.

        """
        return self.metering.get_counts(login_user_id,
                                       timestamp)



    def update_counts(self: DZLLMMeteringManager,
                      user_input: str,
                      response: str,
                      username: str) -> None:
        """Calculate and update token counts based on user and assistant inputs.

        Parameters
        ----------
        user_input : str
            The user's input.
        response : str
            The assistant's response.
        username : str
            The username of the user.

        Returns
        -------
        None

        """
        timestamp = datetime.now(timezone("Asia/Kolkata")).date()
        input_tokens_count = self.token_counter.count_tokens(user_input)
        question_count = 1
        output_tokens_count =  self.token_counter.count_tokens(response)
        self.metering.update_counts(username,
                                    input_tokens_count,
                                    output_tokens_count,
                                    question_count=question_count,
                                    timestamp=timestamp)

    def __call__(self: DZLLMMeteringManager, user_input: str,\
        response: str, username: str) -> None:
        """Allow calling the Meter object directly.

        Parameters
        ----------
        user_input : str
            The user's input.
        response : str
            The assistant's response.
        username : str
            The username of the user.

        Returns
        -------
        None

        """
        return self.update_counts(user_input, response, username)

    def format_database_data(self: DZLLMMeteringManager, data: list) -> list:
        """Process data retrieved from the database and format it for response.

        Parameters
        ----------
        data : list
            The data retrieved from the database.

        Returns
        -------
        list
            A list containing dictionaries with formatted data.

        """
        if data is not None:
            response = []
            for item in data:
                input_tokens = (item[0] if item[0]
                                is not None else 0)
                output_tokens = (item[1] if item[1]
                                 is not None else 0)

                response.append({
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "question_count": item[2],
                    "total_count": input_tokens + output_tokens,
                    "date": str(item[3]),
                })

            return response
        return []


    def get_total_tokens_count_for_user_method(self: DZLLMMeteringManager,\
        username: str) -> list:
        """Retrieve and format total token counts for a user.

        Parameters
        ----------
        username : str
            The username for which token counts are retrieved.

        Returns
        -------
        list
            A list containing dictionaries with formatted data.

        """
        data = self.metering.get_total_tokens_count_for_user(username)
        return self.format_database_data(data)



    def get_tokens_count_for_user_in_timerange_method(self: DZLLMMeteringManager,
                                                   username: str,
                                                   timerange: str) -> list:
        """Retrieve and formats token counts for a user within a specific time range.

        Parameters
        ----------
        username : str
            The username for which token counts are retrieved.
        timerange : str
            The time range for which counts are retrieved.

        Returns
        -------
        list
            A list containing dictionaries with formatted data.

        """
        data = self.metering.get_tokens_count_for_user_in_timerange(username,timerange)
        return self.format_database_data(data)

    def get_total_tokens_count_for_user(self: DZLLMMeteringManager) -> list[Any]:
        """Retrieve total token counts for a user.

        Returns
        -------
        List[Any]
            A list containing the total token counts for the user.

        """
        if self.session['login_type'] == "Google":
                username = self.session.get("profile", {}).get("email", "")
                pass
        elif self.session['login_type'] == "Microsoft":
            username = self.session.get('profile', {}).get('userPrincipalName', "")
            print(f"recorded email: {username}", flush = True)
            pass
        else:
            pass
        result = self.get_total_tokens_count_for_user_method(username)
        return jsonify(result)


    def get_tokens_count_for_user_in_timerange(self: DZLLMMeteringManager) ->\
        list[Any]:
        """Retrieve token counts for a user within a specific time range.

        Returns
        -------
        List[Any]
            A list containing the token counts for the user
            within the specified time range.

        """
        if self.session['login_type'] == "Google":
            username = self.session.get("profile", {}).get("email", "")
            pass
        elif self.session['login_type'] == "Microsoft":
            username = self.session.get('profile', {}).get('userPrincipalName', "")
            print(f"recorded email: {username}", flush = True)
            pass
        else:
            pass
        timerange = request.args.get("time_range")
        result = self.get_tokens_count_for_user_in_timerange_method(username,timerange)
        return jsonify(result)
