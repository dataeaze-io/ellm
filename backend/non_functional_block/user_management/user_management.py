"""user management route module."""

from backend.non_functional_block.user_management.user_management_handler import (
    DZUserManagementHandler,
)
from dynaconf import Dynaconf
from flask import Flask, session, jsonify


class DZUserManagement:
    """Class for handling user management routes."""

    def __init__(self: "DZUserManagement",
                 session: session,
                 app: Flask,
                 cfg: Dynaconf) -> None:
        """Initialize the UserManagementWrapper with a UserManagementHandler instance.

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
        self.handler = DZUserManagementHandler(cfg=cfg)
        self.register_routes()

    def create_user(self: "DZUserManagement",
                    username: str,
                    firstname: str,
                    lastname: str,
                    login_type: str) -> int:
        """Create a new user in the system.

        Parameters
        ----------
        username : str
            The username of the user.
        firstname : str
            The first name of the user.
        lastname : str
            The last name of the user.
        login_type : str
            The type of login (e.g., Google).

        Returns
        -------
        int
            The user ID of the newly created user.

        """
        try:
            return self.handler.create_user(username, firstname, lastname, login_type)
        except KeyError:
            return jsonify({"error": "Error creating user"}), 500

    def get_users_list(self: "DZUserManagement") -> list:
        """Retrieve details of a user by their username.

        Returns
        -------
        str
            A JSON string containing user details.

        """
        try:
            return self.handler.get_users_list()
        except KeyError:
            return jsonify({"error":"Error getting user list"}),500

    def get_user_details(self: "DZUserManagement") -> str:
        """Retrieve details of a user by their username.

        Parameters
        ----------
        - user_name (str): The username of the user.

        Returns
        -------
        - str: A JSON string containing user details.

        """
        try:
            username = self.session.get("profile", {}).get("email")
            user_details = self.handler.get_user_details(username)
            if user_details is not None:
                return jsonify(user_details)
            return jsonify({"error": "User details not found"}), 404
        except KeyError:
            return jsonify({"error": "Error getting user details"}), 500


    def upsert_user(self: "DZUserManagement",
                    user_name: str,
                    firstname: str,
                    lastname: str,
                    login_type: str) -> None:
        """Update or inserts a user into the system.

        Parameters
        ----------
        user_name : str
            The username of the user.
        firstname : str
            The first name of the user.
        lastname : str
            The last name of the user.
        login_type : str
            The type of login (e.g., Google).

        Returns
        -------
        None

        """
        try:
            self.handler.upsert_user(user_name, firstname, lastname, login_type)
        except KeyError:
            return jsonify({"error": "Error upserting user"}), 500
        else:
            return None

    def register_routes(self: "DZUserManagement") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/dz/assistant/users/list")(self.get_users_list)
        self.app.route("/dz/assistant/users/details")(self.get_user_details)
