from backend.non_functional_block.user_management.user_management_handler import DZUserManagementHandler
from flask import jsonify

class DZUserManagement:
    def __init__(self, session,app,cfg):
        """
        Initializes the UserManagementWrapper with a UserManagementHandler instance.
        """
        self.app = app
        self.session=session
        self.handler = DZUserManagementHandler(cfg=cfg)
        self.register_routes()

    def create_user(self, username, firstname, lastname, login_type):
        """
        Creates a new user in the system.

        Parameters:
        - username (str): The username of the user.
        - firstname (str): The first name of the user.
        - lastname (str): The last name of the user.
        - login_type (str): The type of login (e.g., Google).

        Returns:
        - int: The user ID of the newly created user.
        """
        try:
            result = self.handler.create_user(username, firstname, lastname, login_type)
            return result
        except Exception as e:
            print(f"Error creating user: {e}")
            return jsonify({"error": "Error creating user"}), 500

    def get_users_list(self):
        """
        Retrieves a list of usernames from the system.

        Parameters:
        - None

        Returns:
        - list: A list of usernames.
        """
        try:
            result = self.handler.get_users_list()
            return result
        except Exception as e:
            print(f"Error getting user list: {e}")
            return jsonify({"error":"Error getting user list"}),500

    def get_user_details(self):
        """
        Retrieves details of a user by their username.

        Parameters:
        - user_name (str): The username of the user.

        Returns:
        - str: A JSON string containing user details.
        """
        try:
            username = self.session.get('profile', {}).get('email')
            user_details = self.handler.get_user_details(username)
            if user_details is not None:
                return jsonify(user_details)
            else:
                return jsonify({"error": "User details not found"}), 404

        
        except Exception as e:
            print(f"Error getting user details: {e}")
            return jsonify({"error": "Error getting user details"}), 500


    def upsert_user(self,user_name, firstname, lastname, login_type):
        """
        Updates or inserts a user into the system.

        Parameters:
        - user_name (str): The username of the user.
        - firstname (str): The first name of the user.
        - lastname (str): The last name of the user.
        - login_type (str): The type of login (e.g., Google).

        Returns:
        - None
        """
        try:
            self.handler.upsert_user(user_name, firstname, lastname, login_type)
            return None
        except Exception as e:
            print(f"Error upserting user: {e}")
            return jsonify({"error": "Error upserting user"}), 500
                
    def register_routes(self):
        """Registers routes for handling API endpoints."""
        # self.app.add_url_rule('/dz/assistant/users/list', 'list',self.get_users_list, methods=['GET'])
        self.app.route('/dz/assistant/users/list')(self.get_users_list)
        # self.app.add_url_rule('/dz/assistant/users/details', 'details',self.get_user_details, methods=['GET'])
        self.app.route('/dz/assistant/users/details')(self.get_user_details)
