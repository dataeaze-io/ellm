from backend.utils.non_functional_block.audit.llm_audit_manager_handler import DZLLMAuditManagerHandler
from datetime import datetime          
          
class DZLLMAuditManager:
    def __init__(self, cfg):
        """
        Initializes an instance of LLMAuditManagerWrapper with an internal LLMAuditManagerHandler for managing audit events.
        """
        self.audit = DZLLMAuditManagerHandler(cfg=cfg)

    def record_audit_event(self, user_id, action, action_ts, action_status, action_error, action_details,creation_ts,update_ts):
        """
        Records an audit event using the underlying LLMAuditManagerHandler.

        Parameters:
        - user_id (str): The unique identifier of the user.
        - action (str): The type of action performed by the user.
        - action_ts (str): The timestamp when the action occurred.
        - action_status (str): The status of the action (e.g., success or failure).
        - action_error (str): Details of any error that occurred during the action (empty if no error).
        - action_details (str): Additional details about the action.
        - creation_ts (str): The timestamp when the audit record was created.
        - update_ts (str): The timestamp when the audit record was last updated.

        Returns:
        - None: The function does not return any value directly; it relies on the LLMAuditManagerHandler for execution.
        """
        return self.audit.record_audit_event(user_id, action, action_ts, action_status, action_error, action_details,creation_ts,update_ts)
       

    def record_user_login(self,login_type, login_username):
        """
        Records a user login event using the underlying LLMAuditManagerHandler.

        Parameters:
        - login_type (str): The type of login (e.g., username/password, social media login).
        - login_username (str): The username used for login.
        - login_date_ts (str): The timestamp when the login occurred.

        Returns:
        - None: The function does not return any value directly; it relies on the LLMAuditManagerHandler for execution.
        """
        current_date = datetime.now()
        return self.audit.record_user_login(login_type, login_username,current_date)
        

    def handle_login(self, username, action_error, usr_info):
        current_date = datetime.now()
        action_status = 'Success' if usr_info else 'Fail'
        action_details = 'User logged in successfully' if usr_info else 'User login failed'
        self.record_audit_event(
            user_id=username,
            action="Login",
            action_ts=current_date,
            action_status=action_status,
            action_error=action_error,
            action_details=action_details,
            creation_ts=current_date,
            update_ts=current_date
        )
        


    def handle_logout(self, username, action_error, access_token):
        current_date = datetime.now()
        action_status = 'Success' if access_token else 'Fail'
        action_details = 'User logged out successfully' if access_token else 'User login failed'
        self.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status=action_status,
            action_error=action_error,
            action_details=action_details,
            creation_ts=current_date,
            update_ts=current_date
        )
       