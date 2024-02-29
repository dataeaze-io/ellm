from backend.utils.non_functional_block.user_management.user_management_handler import DZUserManagementHandler

class DZUserManagement:
    def __init__(self, cfg):
        """
        Initializes the UserManagementWrapper with a UserManagementHandler instance.
        """
        self.handler = DZUserManagementHandler(cfg=cfg)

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
            return None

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
            return None

    def get_user_details(self, user_name):
        """
        Retrieves details of a user by their username.

        Parameters:
        - user_name (str): The username of the user.

        Returns:
        - str: A JSON string containing user details.
        """
        try:
            result = self.handler.get_user_details(user_name)
            return result
        except Exception as e:
            print(f"Error getting user details: {e}")
            return None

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
            result = self.handler.upsert_user(user_name, firstname, lastname, login_type)
            return result
        except Exception as e:
            print(f"Error upserting user: {e}")
            return None