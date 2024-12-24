"""Module for the DZLLMAuditManager class."""

from datetime import datetime

from backend.non_functional_block.audit.llm_audit_manager_handler import (
    DZLLMAuditManagerHandler,
)
from dynaconf import Dynaconf
from pytz import timezone


class DZLLMAuditManager:
    """Class for managing audit events."""

    def __init__(self: "DZLLMAuditManager", user_db: str,cfg: Dynaconf,session:dict,app) -> None:
        """Initialize an instance of LLMAuditManagerWrapper.

        Parameters
        ----------
        cfg : Dynaconf
            Configuration settings for the audit manager.

        """
        self.user_db= user_db
        self.session=session
        self.audit = DZLLMAuditManagerHandler(user_db=self.user_db,cfg=cfg,session=self.session)
        self.app=app

    def record_audit_event(self: "DZLLMAuditManager",
                           user_id: str, action: str,
                           action_ts: str,
                           action_status: str,
                           **kwargs: dict,
                           ) -> None:
        """Record an audit event using the underlying LLMAuditManagerHandler.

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
        return self.audit.record_audit_event(user_id, action, action_ts,
                                             action_status, action_error=action_error,
                                             action_details=action_details,
                                             creation_ts=creation_ts,
                                             update_ts=update_ts)

    def record_user_login(self: "DZLLMAuditManager",
                          login_type: str,
                          login_username: str) -> None:
        """Record a user login event using the underlying LLMAuditManagerHandler.

        Parameters
        ----------
        login_type : str
            The type of login
        login_username : str
            The username used for login.

        """
        login_ts = datetime.now(timezone("Asia/Kolkata"))
        return self.audit.record_user_login(login_type,
                                            login_username, login_ts)

    def handle_login(self: "DZLLMAuditManager", username: str, action_error:
                     str) -> None:
        """Handle the login action.

        Args:
        ----
            username : str
                The username of the user
                attempting to log in.
            action_error : str
                Details of any error that
                occurred during the login action.
            usr_info : json
                Additional information about the user,
                if available.

        Returns:
        -------
            None

        """
        current_date = datetime.now(timezone('Asia/Kolkata'))
        action_status = "Success" if username else "Fail"
        action_details = ("User logged in successfully" if username
                          else "User login failed")
        self.record_audit_event(
            user_id=username,
            action="Login",
            action_ts=current_date,
            action_status=action_status,
            action_error=action_error,
            action_details=action_details,
            creation_ts=current_date,
            update_ts=current_date,
        )

    def handle_logout(self: "DZLLMAuditManager", username: str, action_error: str,
                      access_token: str)->None:
        """Handle the logout action.

        Args:
        ----
            username : str
                The username of the user attempting to log out.
            action_error : str
                Details of any error that occurred
                                  during the logout action.
            access_token : str
                The access token associated with
                                  the user's session.

        Returns:
        -------
            None

        """
        current_date = datetime.now(timezone("Asia/Kolkata"))
        action_status = "Success" if access_token else "Fail"
        action_details = ("User logged out successfully" if access_token
                          else "User logout failed")
        self.record_audit_event(
            user_id=username,
            action="Logout",
            action_ts=current_date,
            action_status=action_status,
            action_error=action_error,
            action_details=action_details,
            creation_ts=current_date,
            update_ts=current_date,
        )
