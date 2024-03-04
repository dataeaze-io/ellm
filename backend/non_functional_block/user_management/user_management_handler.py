from backend.functional_blocks.state_db_manager import DZStateDBManager
from datetime import datetime
import json


check_user_query = "SELECT user_id FROM cfg_users WHERE user_name = '{username}';"
insert_user_query = '''
            INSERT INTO cfg_users (user_name, firstname, lastname, creation_ts, login_type)
            VALUES ('{username}', '{firstname}', '{lastname}', '{creation_datetime}', '{login_type}')
        '''
get_user_list_query ='SELECT user_name FROM cfg_users'
get_user_details_query ="SELECT * FROM cfg_users WHERE user_name = '{user_name}'"
update_user_query = """UPDATE cfg_users SET firstname = '{firstname}', lastname = '{lastname}', user_name = '{user_name}', login_type = '{login_type}'
                WHERE user_id = {user_id} """
# check_user_query_update = 'SELECT user_id FROM cfg_users WHERE username = {user_id}'


class DZUserManagementHandler:
    def __init__(self, cfg):
        """
        Initializes the UserManagementHandler with a StateDBManager instance.
        """
        rdbms_name = cfg['RDBMS']['RDBMS_NAME']
        username = cfg['RDBMS']['USERNAME']
        password = cfg['RDBMS_PASSWORD']['PASSWORD']
        host = cfg['RDBMS']['HOST']
        database_name = cfg['RDBMS']['DATABASE_NAME']
        
        self.RDBMS_USER_MANAGEMENT_URL = f'{rdbms_name}://{username}:{password}@{host}'
        self.RDBMS_USER_MANAGEMENT_DB = database_name
        
        self.db_manager = DZStateDBManager(self.RDBMS_USER_MANAGEMENT_URL, self.RDBMS_USER_MANAGEMENT_DB)
       
    def create_user(self, username, firstname, lastname, login_type):
        """
        Creates a new user in the system or returns the existing user ID if the user already exists.

        Parameters:
        - username (str): The username of the user.
        - firstname (str): The first name of the user.
        - lastname (str): The last name of the user.
        - login_type (str): The type of login (e.g., Google).

        Returns:
        - int: The user ID of the newly created or existing user.
        """
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        if existing_user:
            return existing_user[0][0]

        # Insert new user
        creation_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(creation_datetime)

        insert_query = insert_user_query.format(username=username,firstname=firstname,lastname=lastname,creation_datetime=creation_datetime,login_type=login_type)
        new_user_id = self.db_manager.execute_query(insert_query)

        # Return user_id of the newly created user
        return new_user_id if new_user_id else None

    def get_users_list(self):
        """
        Retrieves a list of usernames from the system.

        Parameters:
        - None

        Returns:
        - list: A list of usernames.
        """
        users_list = [row[0] for row in self.db_manager.execute_query(get_user_list_query)]
        print('users_list: ',users_list)
        return users_list

    def get_user_details(self, user_name):
        """
        Retrieves details of a user by their username.

        Parameters:
        - user_name (str): The username of the user.

        Returns:
        - str: A JSON string containing user details.
        """
        query = get_user_details_query.format(user_name=user_name)
        user_details = self.db_manager.execute_query(query)
        if user_details:
            # Assuming the tuple structure is (id, email, first_name, last_name, platform, time)
            id_, email, first_name, last_name, platform, time = user_details[0]
            user_details_dict = {'id': id_, 
                                'username': email, 
                                'first_name': first_name, 
                                'last_name': last_name, 
                                'login_type': platform, 
                                'datetime_field': str(time)}

            print("user_details: ", user_details_dict)
            return json.dumps(user_details_dict)
        else:
            print("user_details: None")
            return None
        
    def upsert_user(self, username, firstname, lastname,login_type):
        """
        Updates or inserts a user into the system.

        Parameters:
        - username (str): The username of the user.
        - firstname (str): The first name of the user.
        - lastname (str): The last name of the user.
        - login_type (str): The type of login (e.g., Google).

        Returns:
        - None
        """
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        print(existing_user)

        if existing_user:
            try:
                
                update_query = update_user_query.format(firstname=firstname,lastname=lastname,username=username,user_id=existing_user)
                affected_rows = self.db_manager.execute_query(update_query)  # <- Note the change here
                print(affected_rows)

                self.db_manager.execute_query(update_query)
                
            except Exception as e:
                print(f"Error updating user: {e}")
        else:
            self.create_user(username,firstname,lastname,login_type)
