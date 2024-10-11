"""user management handler module."""

from datetime import datetime

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf
from pytz import timezone
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib


check_user_query = """SELECT user_id FROM cfg_users WHERE
                user_name = '{username}';"""
                
check_user_query_by_id = """SELECT user_id FROM cfg_users WHERE
                user_id = '{user_id}';"""
insert_user_query = """
            INSERT INTO cfg_users (user_name,
            firstname, lastname, creation_ts,
            invitation_status)
            VALUES ('{username}', '{firstname}',
            '{lastname}', '{creation_datetime}',
            '{invitation_status}')
        """
get_user_list_query ="SELECT user_name FROM cfg_users"
get_user_details_query ="""SELECT * FROM cfg_users"""
update_user_query = """UPDATE cfg_users SET firstname = '{firstname}',
                lastname = '{lastname}', user_name = '{username}',
                login_type = '{login_type}'
                WHERE user_id = {user_id} """

update_status_user_query = """UPDATE cfg_users SET firstname = '{firstname}',
                lastname = '{lastname}',
                invitation_status = '{invitation_status}'
                WHERE user_name = '{username}' """

circular_actions_insert_query = """INSERT INTO circular_actions
(user_id,circular_number,action_status,comment,date)
VALUES( '{user_id}', '{circular_number}', '{action_status}',
'{comment}','{date}')"""

delete_user_query = """
DELETE FROM cfg_users WHERE user_id = {user_id};
"""


insert_invitation_query = """
INSERT INTO user_invitations (invitee_email, inviter_email,created_at)
VALUES ('{invitee_email}','{inviter_email}', '{created_at}')
"""

class DZUserManagementHandler:
    """Class for handling user management operations."""

    def __init__(self: "DZUserManagementHandler", cfg: Dynaconf,session) -> None:
        """Initialize the UserManagementHandler with a StateDBManager instance.

        Parameters
        ----------
        cfg : Dynaconf
            Configuration object containing database connection details.

        """
        self.smtp_host = cfg.get("SMTP.SMTP_HOST")
        self.smtp_port = cfg.get("SMTP.SMTP_PORT", 587)
        self.smtp_email = cfg.get("SMTP.SMTP_EMAIL")
        self.smtp_password = cfg.get("SMTP.SMTP_PASSWORD")
        self.domain = cfg.get("DOMAIN")
        
        self.session = session
        self.cfg = cfg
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
        
    def is_invited_user(self, username):
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        print("existing_user",existing_user,flush=True)
        
        if existing_user: 
            return True
        else:
            return False

    def create_user(self: "DZUserManagementHandler",
                    username: str,
                    firstname: str,
                    lastname: str,
                    invitation_status: str) -> int:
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
        try:
            print("in create user.....",flush=True)
            check_query = check_user_query.format(username=username)
            existing_user = self.db_manager.execute_query(check_query)
            print("existing user....",existing_user,flush=True)
            if existing_user:
                return {"status": "existing"}

            # Insert new user
            creation_datetime = (datetime.now(timezone("Asia/Kolkata")).
                                strftime("%Y-%m-%d %H:%M:%S"))
            insert_query = insert_user_query.format(username=username,
                                                    firstname=firstname,
                                                    lastname=lastname,
                                                    creation_datetime=creation_datetime,
                                                    invitation_status=invitation_status)
            print("insert_query..",insert_query,flush=True)
            result = self.db_manager.execute_query(insert_query)
            if result:
                return {"status": "created"}
            else:
                raise ValueError("Failed to retrieve the newly created user's ID")

        except Exception as e:
            print(f"Error in create_user: {str(e)}", flush=True)
            raise
    
    def update_user_status(self: "DZUserManagementHandler",
                       username: str,
                       firstname: str,
                       lastname: str,    
                       invitation_status: str) -> dict:
        """Update an existing user's details.

        Parameters
        ----------
        user_id : int
            The ID of the user to update.
        firstname : str
            The first name of the user.
        lastname : str
            The last name of the user.
        username : str
            The updated username of the user.
        invitation_status : str
            The updated invitation status of the user.

        Returns
        -------
        dict
            Status of the update operation.

        """
        try:
            # Check if user exists by user_id
            check_query = check_user_query.format(username=username)
            existing_user = self.db_manager.execute_query(check_query)
            print(f"Checking if user with ID {username} exists...", existing_user, flush=True)
            
            if not existing_user:
                return {"status": "user_not_found"}

            # Update the user details
            update_query = update_status_user_query.format(firstname=firstname,
                                                    lastname=lastname,
                                                    username=username,
                                                    invitation_status=invitation_status)
            print(f"Update query: {update_query}", flush=True)
            result = self.db_manager.execute_query(update_query)
            if result:
                return {"status": "updated"}
            else:
                return {"status": "update_failed"}

        except Exception:
            print("Error in update_user_status", flush=True)
            raise

    def get_users_list(self: "DZUserManagementHandler") -> list:
        """Retrieve a list of usernames from the system.

        Returns
        -------
        list
            A list of usernames.

        """
        return  [row[0] for row in
                      self.db_manager.execute_query(get_user_list_query)]

    def get_user_details(self: "DZUserManagementHandler") -> str:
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
        user_details = self.db_manager.execute_query(get_user_details_query)
        result = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in user_details]
        # if user_details:
        #     id_, email, first_name, last_name, platform, time = user_details[0]
        #     return {"id": id_,
        #                         "username": email,
        #                         "first_name": first_name,
        #                         "last_name": last_name,
        #                         "login_type": platform,
        #                         "datetime_field": str(time)}
        print("result.....",result,flush=True)
        return result

    def upsert_user(self: "DZUserManagementHandler", user_id,username: str,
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
        print("exisring user......",existing_user,flush=True)
        if existing_user:
            user_id = existing_user[0][0]
            update_query = update_user_query.format(firstname=firstname,
                                                        lastname=lastname,
                                                        username=username,
                                                        user_id=user_id,
                                                        login_type=login_type)
            self.db_manager.execute_query(update_query)
            return {"status": "updated"}
           
        else:
            return {"status": "not_exist"}
        
    def delete_user(self: "DZUserManagementHandler", user_id: int) -> dict:
        """Delete a user by their user_id.

        Parameters
        ----------
        user_id : int
            The ID of the user to be deleted.

        Returns
        -------
        dict
            A dictionary indicating success or an error message.
        """
        # Check if the user exists
        check_query = check_user_query_by_id.format(user_id=user_id)
        existing_user = self.db_manager.execute_query(check_query)
        
        if existing_user:
            try:
                # If user exists, delete them
                query = delete_user_query.format(user_id=user_id)
                result = self.db_manager.execute_query(query)

                if result:
                    return {"message": "User deleted successfully"}
                else:
                    return {"error": "Failed to delete user"}

            except Exception as e:
                return {"error": f"An error occurred while deleting user: {str(e)}"}
        else:
            return {"error": "User does not exist"}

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
        
    def invite_user(self:"DZUserManagementHandler",invitee_email: str,firstname,lastname,invitation_status) -> dict:
        """Invite a new user to the system.

        Parameters
        ----------
        inviter_id : int
            The user ID of the person sending the invitation.
        invitee_email : str
            The email address of the person being invited.

        Returns
        -------
        dict
            A dictionary containing the status of the invitation.
        """
        # try:
        # Check if the invitee already exists
        check_query = check_user_query.format(username=invitee_email)
        existing_user = self.db_manager.execute_query(check_query)
        print("existing_user..",existing_user,flush=True)
        if existing_user:
            return {"status": "existing_user"}
        
        # Get current datetime
        created_at = datetime.now(timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")
        inviter_email = self.session.get("email", "UNKNOWN")      
        print(f"inviter_email: {inviter_email}", flush=True)
        print(1111111111111111111111,flush=True)
        self.create_user(invitee_email,firstname,lastname,invitation_status)
        
        # Insert the invitation into the database
        insert_query = insert_invitation_query.format(
            invitee_email=invitee_email,
            inviter_email=inviter_email,
            created_at=created_at
        )
        self.db_manager.execute_query(insert_query)

        # Send invitation email
        self.send_invitation_email(invitee_email)

        return {"status": "invited"}

        # except Exception as e:
        #     print(f"Error in invite_user: {str(e)}", flush=True)
        #     return {"status": "error", "message": str(e)}

    def send_invitation_email(self:"DZUserManagementHandler", invitee_email: str) -> None:
        """
        Send an invitation email to the specified invitee.

        This method constructs an invitation email using a predefined HTML template,
        configures the SMTP connection using provided settings, and sends the email
        to the specified invitee's email address. The email includes a personalized
        greeting and an invitation link.

        Parameters:
            invitee_email (str): The email address of the invitee to whom the invitation 
                                will be sent. The email should be a valid format.

        Raises:
            ValueError: If any SMTP configuration (host, port, email, or password) 
                        is not set in the configuration.
            smtplib.SMTPException: If there are issues with the SMTP connection or 
                                sending the email.
            Exception: For any other unexpected errors that occur during the 
                    execution of the method.
                    
        Example:
            user_management_handler.send_invitation_email("invitee@example.com")
        """       
        # Check SMTP configuration
        if not self.smtp_host:
            raise ValueError("SMTP host is not configured. Please set SMTP_HOST in your configuration.")
        if not self.smtp_port:
            raise ValueError("SMTP port is not configured. Please set SMTP_PORT in your configuration.")
        if not self.smtp_email:
            raise ValueError("SMTP email is not configured. Please set SMTP_EMAIL in your configuration.")
        if not self.smtp_password:
            raise ValueError("SMTP password is not configured. Please set SMTP_PASSWORD in your configuration.")

        print(f"SMTP Configuration: Host={self.smtp_host}, Port={self.smtp_port}, Email={self.smtp_email}", flush=True)

        # Prepare email content
        invitee_name = invitee_email.split('@')[0].replace('.', ' ').title()
        invitation_link = f"{self.domain}"
        html_template = self.cfg["TEMPLATES"]["INVITE_USER_MESSAGE"]       
        html_body = html_template.replace('{{invitee_name}}', invitee_name)\
                            .replace('{{invitee_email}}', invitee_email)\
                            .replace('{{invitation_link}}', invitation_link)

        msg = MIMEMultipart()
        msg['From'] = self.smtp_email
        msg['To'] = invitee_email
        msg['Subject'] = "Invitation to Complieaze"
        msg.attach(MIMEText(html_body, 'html'))

        server = None
        try:
            print(f"Connecting to SMTP server: {self.smtp_host}:{self.smtp_port}", flush=True)
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.set_debuglevel(1)  # Enable debug output
            
            print("Saying hello to the server", flush=True)
            server.ehlo()
            
            if server.has_extn('STARTTLS'):
                print("Starting TLS", flush=True)
                server.starttls()
                server.ehlo()  # Re-identify ourselves over TLS connection
            
            print("Logging in", flush=True)
            server.login(self.smtp_email, self.smtp_password)
            
            print("Sending email", flush=True)
            server.send_message(msg)
            print(f"Invitation email sent to {invitee_email}", flush=True)
        
        except smtplib.SMTPException as e:
            print(f"SMTP error occurred: {str(e)}", flush=True)
            raise
        except Exception as e:
            print(f"An error occurred while sending the invitation email: {str(e)}", flush=True)
            raise
        finally:
            if server:
                print("Closing SMTP connection", flush=True)
                server.quit()