"""user management handler module."""

from datetime import datetime

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf
from pytz import timezone
import urllib.parse

check_user_query = """SELECT user_id FROM cfg_users WHERE
                user_name = '{username}';"""
insert_user_query = """
            INSERT INTO cfg_users (user_name,
            firstname, lastname, creation_ts,
            login_type)
            VALUES ('{username}', '{firstname}',
            '{lastname}', '{creation_datetime}',
            '{login_type}')
        """
get_user_list_query ="SELECT user_name FROM cfg_users"
get_user_details_query ="""SELECT * FROM cfg_users WHERE
                    user_name = '{user_name}'"""
update_user_query = """UPDATE cfg_users SET firstname = '{firstname}',
                lastname = '{lastname}', user_name = '{user_name}',
                login_type = '{login_type}'
                WHERE user_id = {user_id} """

circular_actions_insert_query = """INSERT INTO circular_actions
(user_id,circular_number,action_status,comment,date)
VALUES( '{user_id}', '{circular_number}', '{action_status}',
'{comment}','{date}')"""

class DZUserManagementHandler:
    """Class for handling user management operations."""

    def __init__(self: "DZUserManagementHandler", cfg: Dynaconf) -> None:
        """Initialize the UserManagementHandler with a StateDBManager instance.

        Parameters
        ----------
        cfg : Dynaconf
            Configuration object containing database connection details.

        """
        rdbms_name = cfg["RDBMS.USER"]["RDBMS_NAME"]
        username = cfg["RDBMS.USER"]["USERNAME"]
        password = cfg["RDBMS_PASSWORD"]["USER_PASSWORD"]
        host = cfg["RDBMS.USER"]["HOST"]
        database_name = cfg["RDBMS.USER"]["DATABASE_NAME"]
        encoded_password = urllib.parse.quote_plus(password)
        self.RDBMS_USER_MANAGEMENT_URL = f"{rdbms_name}://{username}:{encoded_password}@{host}"
        self.RDBMS_USER_MANAGEMENT_DB = database_name

        self.db_manager = DZStateDBManager(self.RDBMS_USER_MANAGEMENT_URL,
                                           self.RDBMS_USER_MANAGEMENT_DB)

    def create_user(self: "DZUserManagementHandler",
                    username: str,
                    firstname: str,
                    lastname: str,
                    login_type: str) -> int:
        """Create a new user.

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
            The user ID of the newly created or existing user.

        """
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        if existing_user:
            return existing_user[0][0]

        # Insert new user
        creation_datetime = (datetime.now(timezone("Asia/Kolkata")).
                             strftime("%Y-%m-%d %H:%M:%S"))
        insert_query = insert_user_query.format(username=username,
                                                firstname=firstname,
                                                lastname=lastname,
                                                creation_datetime=creation_datetime,
                                                login_type=login_type)
        new_user_id = self.db_manager.execute_query(insert_query)

        # Return user_id of the newly created user
        return new_user_id if new_user_id else None

    def get_users_list(self: "DZUserManagementHandler") -> list:
        """Retrieve a list of usernames from the system.

        Returns
        -------
        list
            A list of usernames.

        """
        return  [row[0] for row in
                      self.db_manager.execute_query(get_user_list_query)]

    def get_user_details(self: "DZUserManagementHandler", user_name: str) -> str:
        """Retrieve details of a user by their username.

        Parameters
        ----------
        user_name : str
            The username of the user.

        Returns
        -------
        str
            A JSON string containing user details.

        """
        query = get_user_details_query.format(user_name=user_name)
        user_details = self.db_manager.execute_query(query)
        if user_details:
            id_, email, first_name, last_name, platform, time = user_details[0]
            return {"id": id_,
                                "username": email,
                                "first_name": first_name,
                                "last_name": last_name,
                                "login_type": platform,
                                "datetime_field": str(time)}
        return None

    def upsert_user(self: "DZUserManagementHandler", username: str,
                    firstname: str,
                    lastname: str,
                    login_type: str) -> None:
        """Update or inserts a user into the system.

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
        None

        """
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        if existing_user:
            try:
                update_query = update_user_query.format(firstname=firstname,
                                                        lastname=lastname,
                                                        username=username,
                                                        user_id=existing_user)
                self.db_manager.execute_query(update_query)
            except KeyError as e:
                return(f"Error updating user: {e}")
        else:
            return self.create_user(username,firstname,lastname,login_type)

    def circular_actions_insert_data(self: "DZUserManagementHandler",
                                     user_id: str,
                                     circular_number: str,
                                     action_status: str,
                                     comment: str, date: str) -> None:
        """Insert circular actions data into the database.

        Args:
        ----
            self (DZUserManagementHandler): The instance of the user management handler.
            user_id (str): The ID of the user performing the action.
            circular_number (str): The circular number associated with the action.
            action_status (str): The status of the action.
            comment (str): Additional comment related to the action.
            date (str): The date of the action in the format 'YYYY-MM-DD'.

        Returns:
        -------
            None: Returns None if the operation is successful.

        Raises:
        ------
            dict: Returns a dictionary with an "error",
            key containing the error message if an exception occurs.

        """
        try:
            query = circular_actions_insert_query.format(user_id=user_id,
            circular_number=circular_number,
            action_status=action_status,
            comment=comment,date=date)
            # Use db_manager to execute the query
            return self.db_manager.execute_query(query)
        except KeyError as e:
            return {"error": str(e)}
