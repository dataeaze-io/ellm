"""Usage limit controller module."""

import json

from src.backend.non_functional_block.usage_limit_controller.usage_limit_controller_handler import (
    DZUsageLimitControllerHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, session


class DZUsageLimitController:
    """Class for route handling usage limit controller operations."""

    def __init__(self: "DZUsageLimitController",
                 session: session,
                 app:Flask,
                 cfg: Dynaconf,
                 user_db:str) -> None:
        """Initialize the instance.

        Parameters
        ----------
        session : Session
            The Flask session object.
        app : Flask
            The Flask application instance.
        cfg : Dynaconf
            Configuration object containing database connection details.

        """
        self.app = app
        self.session=session
        self.user_db=user_db
        self.cfg = cfg
        self.usage_limit_controller =DZUsageLimitControllerHandler(user_db=self.user_db,cfg = self.cfg)
        self.register_routes()

    def register_routes(self: "DZUsageLimitController") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/dz/assistant/usage_limit_controller/get_plans_list")(self.get_plans_list)
        self.app.route("/dz/assistant/usage_limit_controller/get_user_current_plan")(self.get_user_current_plan)
        self.app.route("/dz/assistant/usage_limit_controller/get_user_plan_usage")(self.get_user_plan_usage)
        self.app.route("/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user")(self.check_plan_limit_reached_for_user)


    def upsert_user_plan(self: "DZUsageLimitController",
                    user_id: int,
                    plan_id: int) -> dict:
        """Update or inserts a user's plan into the system.

        Parameters
        ----------
        user_id : int
            The ID of the user.
        plan_id : int
            The ID of the plan.

        Returns
        -------
        dict
            A dictionary containing success status and a message.

        """
        try:
            self.usage_limit_controller.upsert_user_plan(user_id, plan_id)
        except ValueError as e:
            return {"success": False, "message": str(e)}
        else:
            return {"success": True, "message": "User plan successfully updated."}

    def get_plans_list(self: "DZUsageLimitController") -> json:
        """Retrieve the list of available plans.

        Returns
        -------
        Response
            JSON response containing the list of available plans.

        """
        plans_list = self.usage_limit_controller.get_plans_list()
        return jsonify(plans_list)


    def get_user_current_plan(self: "DZUsageLimitController") -> json:
        """Retrieve the current plan of a user.

        Returns
        -------
        Response
            JSON response containing the current plan of the user.

        """
        username = self.session.get("profile", {}).get("email")
        if not username:
            # Handle the case when user_id is not present in the session
            return jsonify({"error": "User ID not found in session"}), 400
        user_current_plan = self.usage_limit_controller.get_user_current_plan(username)
        if not user_current_plan:
            # Handle the case when the user does not have a current plan
            return jsonify({"message": "User does not have a current plan"}), 404
        return jsonify(user_current_plan)


    def get_user_plan_usage(self: "DZUsageLimitController") -> json:
        """Retrieve the usage of a user's plan.

        Returns
        -------
            Response: JSON response containing the usage of the user's plan.

        """
        user_id = self.session.get("profile", {}).get("email")
        user_plan_usage = self.usage_limit_controller.get_user_plan_usage(user_id)
        if user_plan_usage:
            res= {

                "data": user_plan_usage,
                "message": "User plan usage retrieved successfully.",
            }
        else:
            res= {"success": False, "message":
                "User plan not found or no usage data available."}
        return jsonify(res)


    def check_plan_limit_reached_for_user(self: "DZUsageLimitController") -> json:
        """Check if a user has reached the limit of their plan.

        Returns
        -------
        Response
            JSON response indicating whether the plan limit is reached for the user.

        """
        user_id = self.session.get("profile", {}).get("email")
        plan_limit_reached = self.usage_limit_controller.\
            check_plan_limit_reached_for_user(user_id)
        res = {"data": {"limit_reached": plan_limit_reached}}
        return jsonify(res)

