from app.non_functional_block.user_management.user_management_handler import UserManagementHandler
from datetime import datetime

class UserManagementWrapper:
    def __init__(self):
        self.handler = UserManagementHandler()

    def create_user(self, username, firstname, lastname, login_type):
        try:
            result = self.handler.create_user(username, firstname, lastname, login_type)
            return result
        except Exception as e:
            print(f"Error creating user: {e}")
            return None

    def get_users_list(self):
        try:
            result = self.handler.get_users_list()
            return result
        except Exception as e:
            print(f"Error getting user list: {e}")
            return None

    def get_user_details(self, user_name):
        try:
            result = self.handler.get_user_details(user_name)
            return result
        except Exception as e:
            print(f"Error getting user details: {e}")
            return None

    def upsert_user(self, user_name, firstname, lastname, login_type):
        try:
            result = self.handler.upsert_user(user_id, user_name, firstname, lastname, login_type)
            return result
        except Exception as e:
            print(f"Error upserting user: {e}")
            return None