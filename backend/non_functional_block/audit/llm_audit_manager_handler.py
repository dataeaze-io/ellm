"""Module description: LLMAuditManagerHandler."""

import urllib.parse

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf

audit_insert_query ="""
INSERT INTO user_actions_audit (user_id, action,
action_ts, action_status, action_error, action_details,creation_ts,
update_ts)VALUES ('{user_id}', '{action}', '{action_ts}',
'{action_status}', '{action_error}', '{action_details}','{creation_ts}','{update_ts}')
"""
audit_select_query = """
SELECT 1 FROM unique_users WHERE
login_username = '{login_username}'
"""
audit_record_insert_query = """
INSERT INTO unique_users (login_type, login_username,
first_login_date_ts)VALUES ('{login_type}',
'{login_username}', '{login_date_ts}')
"""


class DZLLMAuditManagerHandler:
    """Handles auditing operations for user actions and logins."""

    def __init__(self: "DZLLMAuditManagerHandler", cfg: Dynaconf) -> None:
        """Initialize the LLMAuditManagerHandler.

        Parameters
        ----------
        cfg : dict
            Configuration dictionary containing RDBMS information.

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

    def record_audit_event(self: "DZLLMAuditManagerHandler",user_id: str,
                           action: str, action_ts: str,
                           action_status: str,
                           **kwargs: dict) -> None:
        """Record an audit event in the user_actions_audit table.

        Parameters
        ----------
        user_id : str
            The unique identifier of the user.
        action : str
            The type of action performed by the user.
        action_ts : str
            The timestamp when the action occurred.
        action_status : str
            The status of the action.
        kwargs : dict
            added parameters 'action_error','action_details','creation_ts','update_ts'.

        """
        action_error=kwargs.get("action_error",str)
        action_details=kwargs.get("action_details",str)
        creation_ts=kwargs.get("creation_ts",str)
        update_ts=kwargs.get("update_ts",str)
        insert_query = audit_insert_query.format(user_id=user_id, action=action,
                                                action_ts=action_ts,
                                                action_status=action_status,
                                                action_error=action_error,
                                                action_details=action_details,
                                                creation_ts=creation_ts,
                                                update_ts=update_ts)
        self.db_manager.execute_query(insert_query)

    def record_user_login(self: "DZLLMAuditManagerHandler",
                          login_type: str, login_username: str,
                          login_date_ts: str) -> None:
        """Record a user login event.

        Parameters
        ----------
        login_type : str
            The type of login.
        login_username : str
            The username used for login.
        login_date_ts : str
            The timestamp when the login occurred.

        """
        check_query = audit_select_query.format(login_username=login_username)
        existing_user = self.db_manager.execute_query(check_query)

        if not existing_user:
            insert_query = audit_record_insert_query.format(login_type=login_type,
                                                            login_username=login_username,
                                                            login_date_ts=login_date_ts)
            self.db_manager.execute_query(insert_query)
