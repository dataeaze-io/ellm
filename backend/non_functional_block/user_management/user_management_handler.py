"""user management handler module."""

import uuid
from datetime import datetime
from dynaconf import Dynaconf
from pytz import timezone
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
from backend.non_functional_block.rbac.rbac_handler import RBACManager


check_user_query = """SELECT user_id FROM cfg_users WHERE
                LOWER(user_name) = LOWER('{username}');"""
                
get_username_query  = """ SELECT user_name FROM cfg_users WHERE
                user_id = '{user_id}';"""
                
check_user_query_by_id = """SELECT user_id FROM cfg_users WHERE
                user_id = '{user_id}';"""
insert_user_query = """
            INSERT INTO cfg_users (user_name,
            firstname, lastname, creation_ts,
            invitation_status,lob)
            VALUES ('{username}', '{firstname}',
            '{lastname}', '{creation_datetime}',
            '{invitation_status}','{lob}')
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
                WHERE LOWER(user_name) = LOWER('{username}') """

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
get_user_list_with_lob_query = "SELECT user_name FROM cfg_users {where_clause}"

class DZUserManagementHandler:
    """Class for handling user management operations."""

    def __init__(self: "DZUserManagementHandler", cfg: Dynaconf,session, user_db:str) -> None:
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
        self.user_db =user_db
        
        self.session = session
        self.cfg = cfg
        self.rbac_handler = RBACManager(session=session, user_db=self.user_db,cfg=self.cfg)

    
    def is_invited_user(self, username):
        check_query = check_user_query.format(username=username)
        existing_user = self.user_db.execute_query(check_query)
        
        if existing_user: 
            return True
        else:
            return False

    def create_user(self: "DZUserManagementHandler",
                    username: str,
                    firstname: str,
                    lastname: str,
                    invitation_status: str,
                    lob) -> int:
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
            check_query = check_user_query.format(username=username)
            existing_user = self.user_db.execute_query(check_query)
            if existing_user:
                return {"status": "existing"}

            # Insert new user
            creation_datetime = (datetime.now(timezone("Asia/Kolkata")).
                                strftime("%Y-%m-%d %H:%M:%S"))
            insert_query = insert_user_query.format(username=username,
                                                    firstname=firstname,
                                                    lastname=lastname,
                                                    creation_datetime=creation_datetime,
                                                    invitation_status=invitation_status,
                                                    lob=lob)
            result = self.user_db.execute_query(insert_query)
            if result:
                return {"status": "created"}
            else:
                raise ValueError("Failed to retrieve the newly created user's ID")

        except Exception:
            print("Error in create_user", flush=True)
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
            existing_user = self.user_db.execute_query(check_query)
            
            if not existing_user:
                return {"status": "user_not_found"}

            # Update the user details
            update_query = update_status_user_query.format(firstname=firstname,
                                                    lastname=lastname,
                                                    username=username,
                                                    invitation_status=invitation_status)
            result = self.user_db.execute_query(update_query)
            if result:
                return {"status": "updated"}
            else:
                return {"status": "update_failed"}

        except Exception:
            print("Error in update_user_status", flush=True)
            raise

    def get_users_list(self: "DZUserManagementHandler",lobs) -> list:
        """Retrieve a list of usernames from the system.

        Returns
        -------
        list
            A list of usernames.

        """
        if lobs:
            # Create a list of `LOWER` statements for the `lobs` filter
            filters =  [f"LOWER(lob) LIKE '%{lob.lower()}%'" for lob in lobs]
        else:
            filters = []

        # Construct the WHERE clause
        where_clause = "WHERE " + " AND ".join(filters) if filters else ""
        query  = get_user_list_with_lob_query.format(where_clause=where_clause)
        print(query,flush=True)
        return  [row[0] for row in
                self.user_db.execute_query(query)]
       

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
        user_details = self.user_db.execute_query(get_user_details_query)
        result = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in user_details]
        # if user_details:
        #     id_, email, first_name, last_name, platform, time = user_details[0]
        #     return {"id": id_,
        #                         "username": email,
        #                         "first_name": first_name,
        #                         "last_name": last_name,
        #                         "login_type": platform,
        #                         "datetime_field": str(time)}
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
        existing_user = self.user_db.execute_query(check_query)
        if existing_user:
            user_id = existing_user[0][0]
            update_query = update_user_query.format(firstname=firstname,
                                                        lastname=lastname,
                                                        username=username,
                                                        user_id=user_id,
                                                        login_type=login_type)
            self.user_db.execute_query(update_query)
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
        existing_user = self.user_db.execute_query(check_query)
        
        if existing_user:
            try:
                # Retrieve the username before deleting the user
                username_query = get_username_query.format(user_id=user_id)
                username_query_result = self.user_db.execute_query(username_query)
                
                if username_query_result:
                    # Assuming username_query_result returns a list of tuples (fetching the first result)
                    username = username_query_result[0][0]  # Extract the username

                    # Delete the user from the database
                    query = delete_user_query.format(user_id=user_id)
                    result = self.user_db.execute_query(query)

                    # Delete the ACL rule associated with the username
                    acl_result = self.rbac_handler.delete_acl_rule_by_username(username)
                    print("acl_result", acl_result, flush=True)

                    if result and acl_result:
                        return {"message": "User deleted successfully"}
                    else:
                        return {"error": "Failed to delete user"}

                else:
                    return {"error": "User does not exist"}

            except Exception as e:
                print(f"An error occurred while deleting the user: {str(e)}", flush=True)
                return {"error": "An error occurred while deleting the user"}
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
            return self.user_db.execute_query(query)
        except KeyError as e:
            return {"error": str(e)}
        
    def invite_user(self:"DZUserManagementHandler",invitee_email: str,firstname,lastname,invitation_status,lob) -> dict:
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
        try:
            # Check if the invitee already exists
            invitee_email = invitee_email.strip()
            check_query = check_user_query.format(username=invitee_email)
            existing_user = self.user_db.execute_query(check_query)
            if existing_user:
                return {"status": "existing_user"}
            
            # Get current datetime
            created_at = datetime.now(timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")
            inviter_email = self.smtp_email
            self.create_user(invitee_email,firstname,lastname,invitation_status,lob)
            
            # Insert the invitation into the database
            insert_query = insert_invitation_query.format(
                invitee_email=invitee_email,
                inviter_email=inviter_email,
                created_at=created_at,
                lob=lob
            )
            self.user_db.execute_query(insert_query)

            # Send invitation email
            self.send_invitation_email(invitee_email)

            return {"status": "invited"}

        except Exception as e:
            print(f"Error in invite_use : {str(e)}", flush=True)
            return {"status": "error", "message": "Error in invite user"}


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
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.set_debuglevel(1)  # Enable debug output
            
            server.ehlo()
            
            if server.has_extn('STARTTLS'):
                server.starttls()
                server.ehlo()  # Re-identify ourselves over TLS connection
            
            server.login(self.smtp_email, self.smtp_password)
            
            server.send_message(msg)
        except Exception as e:
            print(f"An error occurred while sending the invitation email : {str(e)}", flush=True)
            raise
        except smtplib.SMTPException:
            print("SMTP error occurred", flush=True)
            raise
        
        finally:
            if server:
                print("Closing SMTP connection", flush=True)
                server.quit()
    
    def get_user_lob(self,username):
        """Fetch user's LOB from database and add it to the session."""
        user_lob_query = f"""
        SELECT lob FROM cfg_users WHERE LOWER(user_name) = LOWER('{username}');
        """
        print("user_lob_query:", user_lob_query, flush=True)

        user_lob_result = self.user_db.execute_query(user_lob_query)
        print("user_lob_result:", user_lob_result, flush=True)

        if user_lob_result:
            row = user_lob_result[0]
            print("row content:", row, type(row), flush=True)

            user_lob = list(row)  # tuple → list
            print("user_lob (list):", user_lob, flush=True)

            lob_str = ", ".join([str(lob).strip() for lob in user_lob])
            print("lob_str (final):", lob_str, flush=True)
            return lob_str
    
    def get_user_sub_id(self,username):
        """Fetch user's subscription ID from database and add it to the session."""

        #<<<pudate this query & fetch sub id from subscription_details instead of user_subscription
        user_sub_id_query = f"""
        SELECT subscription_id FROM subscription_details WHERE LOWER(username) = LOWER('{username}') and status IN ('Subscribed', 'Active') ; 
        """

        #get subscrpition id from temporal flow itself
        
        print("user_sub_id_query:", user_sub_id_query, flush=True)

        user_sub_id_result = self.user_db.execute_query(user_sub_id_query)
        print("user_sub_id_result:", user_sub_id_result, flush=True)

        if user_sub_id_result:
            row = user_sub_id_result[0]
            print("row content:", row, type(row), flush=True)
            return row
        else:
            print("No subscription ID found for the user.", flush=True)
            return None
        
    def get_user_subscription_plan_id(self,sub_id):
        """Fetch user's plan ID from database and add it to the session."""
        user_plan_id_query = f"""
        SELECT plan_id FROM subscription_details WHERE LOWER(subscription_id) = LOWER('{sub_id[0]}') ; 
        """
        print("user_plan_id_query:", user_plan_id_query, flush=True)
        try:
            user_plan_id_result = self.user_db.execute_query(user_plan_id_query)
            row = user_plan_id_result[0]
        

            if user_plan_id_result:
                row = user_plan_id_result[0]
                print("row content:", row, type(row), flush=True)
                return row
        except Exception as e:
            print(f"Error while fetching plan id : {str(e)}", flush=True)

    def is_session_active(self, user_name: str) -> bool:
        """
        Check if a session is active for the given user and IP address.
        
        Args:
            user_name (str): Username to check
            user_ip (str): IP address to check
            
        Returns:
            bool: True if session is active, False otherwise
        """
        try:
            query = f"""
                SELECT is_active 
                FROM sessions 
                WHERE user_name = '{user_name}' 
            """
            result = self.user_db.execute_query(query)
            if result and result[0][0]:
                return True
            else:
                return False
                
        except Exception as e:
            print(f"Error checking session status: {e}", flush=True)
            return False
    
    def update_session_activity(self, user_name, user_ip):
        """Update the last_activity timestamp for a session"""
        try:
            session_token = str(uuid.uuid4())
        
            deactivate_query = f"""
                delete from sessions 
                WHERE user_name = '{user_name}'
            """
            self.user_db.execute_query(deactivate_query)
            
            insert_query = f"""
                INSERT INTO sessions (user_name, ip_address, session_token, is_active, created_at, last_activity)
                VALUES ('{user_name}', '{user_ip}', '{session_token}', TRUE, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """
            self.user_db.execute_query(insert_query)
            
            self.session['session_token'] = session_token
            return session_token

        except Exception as e:
            print(f"Error updating session activity: {e}", flush=True)
