"""user management route module."""

from datetime import datetime

from src.backend.non_functional_block.user_management.user_management_handler import (
    DZUserManagementHandler,
)
from src.backend.non_functional_block.rbac.rbac_handler import  RBACManager
from dynaconf import Dynaconf
from flask import Flask, jsonify, request,session
from pytz import timezone
from src.backend.temporal_workflows.temporal_utils import TemporalUtils

class DZUserManagement:
    """Class for handling user management routes."""

    def __init__(self: "DZUserManagement",
                 cfg: Dynaconf,
                 app: Flask,
                 session: session,
                 user_db:str,
                text_db:str       
                 ) -> None:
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
        self.user_db=user_db
        self.text_db=text_db
        self.handler = DZUserManagementHandler(cfg=self.cfg, session=session, user_db=self.user_db, text_db=self.text_db)
        self.register_routes()
        self.rbac_handler = RBACManager(session=session,user_db=self.user_db,cfg=self.cfg, text_db=self.text_db)
        
    def register_routes(self: "DZUserManagement") -> None:
        """Register routes for handling API endpoints."""
        self.app.route("/users_list",methods=["POST"])(self.get_users_list)
        self.app.route("/users_details")(self.get_user_details)
        self.app.route("/add_user",methods=["POST"])(self.add_user)
        self.app.route("/invite_user",methods=["POST"])(self.invite_user)
        self.app.route("/edit_user",methods=["POST"])(self.edit_user)
        self.app.route("/delete_user",methods=["POST"])(self.delete_user)

        # self.app.route("/get_regulator")(self.get_regulator)
        self.app.route("/add/circular_action_status",
                       methods=["POST"])(self.circular_actions_insert_data)

    
    def is_invited_user(self, username):
        # Example database call to check if the user exists
        user_data = self.handler.is_invited_user(username)
        user_name = self.session.get("user_name", "")
        name_parts = user_name.split(' ')
        firstname = name_parts[0] if len(name_parts) > 0 else ""
        lastname = name_parts[1] if len(name_parts) > 1 else ""
        # firstname, lastname = self.session.get("user_name", "").split(' ')
        
        if user_data:
            self.update_user_status(username,firstname,lastname)
            return {'invited': True}  # or return user_data if you need more info
        else:
            return {'invited': False}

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
    
    def invite_user(self):
        try:
            data = request.get_json()
            invitee_email = data.get("email_id")
            firstname = "-"
            lastname = "-"
            invitation_status  = "Pending"
            role = data.get("role")
            regulator = data.get("regulators")
            lob = data.get("lob")
            token = data.get("token")
            lob_string = ','.join(lob)
            self.rbac_handler.add_acl_rule(invitee_email, role, regulator,lob_string)
            result = self.handler.invite_user(invitee_email,firstname,lastname,invitation_status,lob_string,token)
            return jsonify(result)
        except KeyError:
            return jsonify({"error": "Error inviting user"}), 500
    
    def update_user_status(self: "DZUserManagement",
                       username: str,
                       firstname: str,
                       lastname: str,
                       ) -> dict:
        try:
            invitation_status = "Accepted"
            return self.handler.update_user_status(username,
                                        firstname,
                                        lastname,
                                        invitation_status)
        except KeyError:
            return jsonify({"error": "Error updating user"}), 500
        
    def add_user(self: "DZUserManagement") -> None:
        try:
            # Extract data from the request body
            data = request.get_json()
            username = data.get("email_id")
            firstname = data.get("firstname")
            lastname = data.get("lastname")
            login_type = "Microsoft"

            # Call the handler to perform the database operations
            result = self.handler.create_user(username, firstname, lastname, login_type)
            
            if result.get("status") == "existing":
                # User already exists, return a 200 OK response
                return jsonify({"message": "User already exists"}), 200
            elif result.get("status") == "created":
                # New user created, return a 201 Created response
                return jsonify({"message": "User created successfully"}), 201
            else:
                # Return an error if the result is unexpected
                return jsonify({"error": "Unexpected result"}), 500

        except KeyError:
            # Handle missing required fields in the request body
            return jsonify({"error": "Missing required data"}), 400
        except Exception:
            # Handle any other errors during the request
            return jsonify({"error": "Error processing request"}), 500


    def get_users_list(self: "DZUserManagement") -> list:
        """Retrieve details of a user by their username.

        Returns
        -------
        str
            A JSON string containing user details.

        """
        try:
            data = request.get_json()
            lobs = data.get("lob")
            return jsonify(self.handler.get_users_list(lobs))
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
            # username = self.session.get("profile", {}).get("email")
            user_details = self.handler.get_user_details()
            if user_details is not None:
                return jsonify(user_details)
            return jsonify({"error": "User details not found"}), 404
        except KeyError:
            return jsonify({"error": "Error getting user details"}), 500


    def edit_user(self: "DZUserManagement") -> None:
        """Update or notify about non-existent users.

        Returns
        -------
        Flask Response
            A JSON response indicating success, failure, or the need to create a new user.
        """
        try:
            # Extract data from the request
            data = request.get_json()
            # Ensure that all required fields are in the data
            if not all(key in data for key in ["user_id", "email_id", "firstname", "lastname"]):
                return jsonify({"error": "Missing required fields in the request"}), 400

            user_id = data.get("user_id")
            user_name = data.get("email_id")
            firstname = data.get("firstname")
            lastname = data.get("lastname")
            login_type = "Microsoft"

            # Call the handler to check or update user
            result = self.handler.upsert_user(user_id, user_name, firstname, lastname, login_type)

            # Handle the result
            if result.get("status") == "updated":
                return jsonify({"message": "User updated successfully"}), 200
            elif result.get("status") == "not_exist":
                return jsonify({"message": "User does not exist. Please add the user first."}), 404
            else:
                return jsonify({"error": "Unexpected result"}), 500

        except KeyError:
            print("KeyError - Missing key", flush=True)
            return jsonify({"error": "Missing required fields in the request"}), 400
        except Exception:
            # Debug: Log the error for troubleshooting
            print("Exception occurred", flush=True)
            return jsonify({"error": "Error upserting user"}), 500


    
    def delete_user(self):
        try:
            data = request.get_json()
            user_id = data.get("user_id")
            if not user_id:
                return jsonify({"error": "user_id  is required"}), 400

            result = self.handler.delete_user(user_id)
            if isinstance(result, int):
                return jsonify({"message": "User not exists"}), 200
            else:
                return jsonify({"message": "User deleted successfully"}), 201

        except KeyError:
            return jsonify({"error": "Missing required data"}), 400
        except Exception :
            return jsonify({"error": "Error creating user"}), 500
        
    
        
    # def get_regulator(self:"DZUserManagement") -> dict:
    #     """Get database statistics and the used regulator."""
    #     try:
    #         self.text_db = relationaldb_handler(config=self.cfg)
    #         mas_circular_query = """SELECT count(*) from docmeta d WHERE
    #         d.meta->>'regulator_document_type' = 'master_circular';"""
    #         mas_direction_query = """SELECT count(*) from docmeta d
    #         WHERE d.meta->>'regulator_document_type' = 'master_direction';"""
    #         circular_query = """SELECT count(*) from docmeta d WHERE
    #         d.meta->>'regulator_document_type' = 'circulars';"""
    #         latest_circular_query = """
    #             SELECT d.meta
    #             FROM docmeta d
    #             WHERE d.meta->>'table_circular_number' IS NOT NULL;
    #         """
    #         mas_circular = self.text_db.execute_query(mas_circular_query)
    #         mas_direction = self.text_db.execute_query(mas_direction_query)
    #         circular = self.text_db.execute_query(circular_query)
    #         latest_circular = self.text_db.execute_query(latest_circular_query)
    #         formatted_date = datetime.now(timezone("Asia/Kolkata")).date()
    #         dates_list = [d["meta"]["date"] for d in latest_circular]
    #         count_dates_list = ([datetime.strptime(i, "%d-%m-%Y").replace
    #             (tzinfo=timezone("Asia/Kolkata")).date() for i in dates_list])
    #         diff_dates = [int((formatted_date - i).days) for i in count_dates_list]
    #         index_date = np.argmin(diff_dates)
    #         db_metadata = {
    #             "Master Circulars" : mas_circular[0],
    #             "Master Directions" : mas_direction[0],
    #             "Circulars": circular[0],
    #             "Latest Circular": latest_circular[index_date]["meta"] \
    #             ["table_circular_number"],
    #             "Latest Circular Date": latest_circular[index_date]["meta"]["date"],
    #         }
    #         # Retrieve the value of REGULATOR key
    #         regulator = self.cfg.get("REGULATOR",
    #                                  "REGULATOR value not found in the config file.")
    #         return jsonify({"regulator": regulator, "metadata": db_metadata})
    #     except KeyError as e:
    #         return jsonify({"error": str(e)})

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

        except KeyError:
            return jsonify({"error"}), 500


    def get_user_sub_id(self:"DZUserManagement",username) -> str:
        """Get the subscription id of the user.

        Returns
        -------
            json: Subscription id

        """
        try:
            sub_id = self.handler.get_user_sub_id(username)
            self.session["subscription_id"] = sub_id[0]
            return sub_id
        except KeyError:
            return jsonify({"error"}), 500
        
        
    def get_user_subscription_plan_id(self:"DZUserManagement",sub_id) -> None:
        """Get the subscription plan of the user.

        Returns
        -------
            json: Subscription plan

        """
        try:
            sub_plan = self.handler.get_user_subscription_plan_id(sub_id)
            print(f"Subscription plan from DB: {sub_plan}", flush=True)
            temporal_utils = TemporalUtils()  # Get the singleton instance
            workflow_plan_id = temporal_utils.query_workflow(
                sub_id[0],
                "get_plan_id" 
            )
            print(f"Workflow plan ID: {workflow_plan_id}")
            self.session["subscription_plan_id"] = workflow_plan_id
            return workflow_plan_id
        except KeyError:
            return jsonify({"error"}), 500
    
    
    def ensure_regulator_access(self: "DZUserManagement", username: str) -> bool:
        """Ensure that the user has access to the regulator with their first name.

        Parameters
        ----------
        firstname : str
            The first name of the user.

        Returns
        -------
        bool
            True if the user has access, False otherwise.
        """
        try:
            workspace = f'{username}_workspace'
            print(f"Ensuring access for user: {username}, Workspace: {workspace}", flush=True)
            if self.rbac_handler.check_duplicate_regulator(workspace):
                if self.rbac_handler.verify_acl_rule(username, workspace):
                    return True
                else:
                    self.rbac_handler.add_acl_rule(username, "Regulator Admin", workspace, None)
                    return True
            else:
                self.rbac_handler.add_regulator(workspace, "creating a separate workspace for the user", None)
                self.rbac_handler.add_acl_rule(username, "Regulator Admin", workspace, None)
                return True
        except Exception as e:
            print(f"Error ensuring regulator access: {str(e)}", flush=True)
            return jsonify({"error": "Error ensuring regulator access"}), 500
    
    def update_session_activity(self: "DZUserManagement", user_name: str, user_ip: str) -> None:
        """Update the last activity timestamp for a session.

        Parameters
        ----------
        user_name : str
            The username of the user.
        user_ip : str
            The IP address of the user.

        """
        try:
            print(f"Updating session activity for user: {user_name}, IP: {user_ip}", flush=True)
            self.handler.update_session_activity(user_name, user_ip)
        except Exception as e:
            print(f"Error updating session activity: {e}", flush=True)

