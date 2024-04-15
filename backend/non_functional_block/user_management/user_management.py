"""user management route module."""

from datetime import datetime

import numpy as np
from backend.core.handler import relationaldb_handler
from backend.non_functional_block.user_management.user_management_handler import (
    DZUserManagementHandler,
)
from dynaconf import Dynaconf
from flask import Flask, jsonify, request, session
from pytz import timezone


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
        self.cfg = cfg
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
            return self.handler.create_user(username,
                                        firstname,
                                        lastname,
                                        login_type)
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
            return jsonify(self.handler.get_users_list())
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
            self.handler.upsert_user(user_name,
                                     firstname,
                                     lastname,
                                     login_type)
        except KeyError:
            return jsonify({"error": "Error upserting user"}), 500
        else:
            return None

    def get_regulator(self:"DZUserManagement") -> dict:
        """Get database statistics and the used regulator."""
        try:
            self.text_db = relationaldb_handler(
                text_database_name=str(self.cfg["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
                rdbms_name=str(self.cfg["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
                username=str(self.cfg["RDBMS"]["TEXTDB"]["USERNAME"]),
                password=str(self.cfg["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
                host=str(self.cfg["RDBMS"]["TEXTDB"]["HOST"]),
                port=int(self.cfg["RDBMS"]["TEXTDB"]["PORT"]),
                database_name=str(self.cfg["RDBMS"]["TEXTDB"]["DATABASE_NAME"]),
            )
            mas_circular_query = """SELECT count(*) from docmeta d WHERE
            d.meta->>'rbi_document_type' = 'master_circular';"""
            mas_direction_query = """SELECT count(*) from docmeta d
            WHERE d.meta->>'rbi_document_type' = 'master_direction';"""
            circular_query = """SELECT count(*) from docmeta d WHERE
            d.meta->>'table_circular_number' IS NOT NULL;"""
            latest_circular_query = """
                SELECT d.meta
                FROM docmeta d
                WHERE d.meta->>'table_circular_number' IS NOT NULL;
            """
            mas_circular = self.text_db.execute_query(mas_circular_query)
            mas_direction = self.text_db.execute_query(mas_direction_query)
            circular = self.text_db.execute_query(circular_query)
            latest_circular = self.text_db.execute_query(latest_circular_query)
            formatted_date = datetime.now(timezone("Asia/Kolkata")).date()
            dates_list = [d["meta"]["date"] for d in latest_circular]
            count_dates_list = ([datetime.strptime(i, "%d.%m.%Y").replace
                (tzinfo=timezone("Asia/Kolkata")).date() for i in dates_list])
            diff_dates = [int((formatted_date - i).days) for i in count_dates_list]
            index_date = np.argmin(diff_dates)
            db_metadata = {
                "Master Circulars" : mas_circular[0],
                "Master Directions" : mas_direction[0],
                "Circulars": circular[0],
                "Latest Circular": latest_circular[index_date]["meta"] \
                ["table_circular_number"],
                "Latest Circular Date": latest_circular[index_date]["meta"]["date"],
            }
            # Retrieve the value of REGULATOR key
            regulator = self.cfg.get("REGULATOR",
                                     "REGULATOR value not found in the config file.")
            return jsonify({"regulator": regulator, "metadata": db_metadata})
        except KeyError as e:
            return jsonify({"error": str(e)})

    def circular_actions_insert_data(self:"DZUserManagement") -> None:
        """Add the action status and comeny to the table.

        Args:
        ----
            self (DZUserManagement): class

        Raises:
        ------
            Exception: User id not found

        Returns:
        -------
            json: Successful message

        """
        try:
            data = request.get_json()

            # Get user ID from the session
            user_id = self.session.get("profile", {}).get("email")
            if user_id is None:
                return ("""User ID not found in session.
                                Please log in.""")


            circular_number = data.get("circular_number")
            action_status = data.get("action_status")
            comment = data.get("comment")
            date = datetime.now(timezone("Asia/Kolkata")).date()
            self.handler.circular_actions_insert_data(user_id,circular_number,action_status,comment,date)
            return jsonify({"message": "Data inserted successfully"}), 200

        except KeyError as e:
            return jsonify({"error": str(e)}), 500


    def register_routes(self: "DZUserManagement") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/dz/assistant/users/list")(self.get_users_list)
        self.app.route("/dz/assistant/users/details")(self.get_user_details)
        self.app.route("/get_regulator")(self.get_regulator)
        self.app.route("/add/circular_action_status",
                       methods=["POST"])(self.circular_actions_insert_data)


