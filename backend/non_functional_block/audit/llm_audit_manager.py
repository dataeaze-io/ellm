"""Module for the DZLLMAuditManager class."""

from datetime import datetime

from backend.non_functional_block.audit.llm_audit_manager_handler import (
    DZLLMAuditManagerHandler,
)
from dynaconf import Dynaconf
from pytz import timezone
from flask import jsonify, request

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
        self.register_routes()
        
    def register_routes(self: "DZLLMAuditManager"):
        self.app.route("/get_users_audit", methods=["GET","POST"])(self.get_users_audit)
        self.app.route("/get_audit_log", methods=["GET","POST"])(self.get_audit_log)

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
    
    def audit_access(self: "DZLLMAuditManager", parameter: dict, use_function_name_as_class_name: bool = False) -> bool:
        """
        Wrapper for the actual audit access method to dynamically pass the `use_function_name_as_class_name` flag.

        Args:
            parameter (dict): Parameters for audit logging.
            use_function_name_as_class_name (bool): If True, log the function name as the command. Otherwise, log the class name.

        Returns:
            bool: True if audit logging is successful, False otherwise.
        """
        try:
            # Call the actual audit_access method with the flag
            return self.audit.audit_access(parameter, use_function_name_as_class_name)
        except Exception as e:
            print(f"Exception in audit_access: {e}", flush=True)
            raise


    def get_users_audit(self: "DZLLMAuditManager"):
        """
        Fetch user audit logs with pagination and filtering options.

        Returns:
            Response: JSON response containing audit logs and total count.
        """
        try:
            data = request.get_json()

            start_date = data.get("start_date", None)
            end_date = data.get("end_date", None)
            username_filter = data.get("username", None)
            command_filter = data.get("command", None)
            regulator_filter = data.get("regulator", None)
            lob_filter = data.get("lob",None)
            page = data.get("page", 1)
            per_page = data.get("per_page", 10)

            # Construct WHERE clause
            filters = []
            if start_date and end_date:
                start_date = f"{start_date} 00:00:00"
                end_date = f"{end_date} 23:59:59"
                filters.append(f"timestamp BETWEEN '{start_date}' AND '{end_date}'")
            if username_filter:
                usernames = ", ".join(f"LOWER('{username}')" for username in username_filter)
                filters.append(f"LOWER(username) IN ({usernames})")
            if command_filter:
                commands = ", ".join(f"LOWER('{cmd}')" for cmd in command_filter)
                filters.append(f"LOWER(command) IN ({commands})")
            if regulator_filter:
                regulators = ", ".join(f"LOWER('{reg}')" for reg in regulator_filter)
                filters.append(f"LOWER(regulator) IN ({regulators})")
            if lob_filter:
                lobs = ", ".join(f"LOWER('{lob}')" for lob in lob_filter)
                filters.append(f"LOWER(lob) IN ({lobs})")

            where_clause = "WHERE " + " AND ".join(filters) if filters else ""

            offset = (page - 1) * per_page

            user_audit, total_count = self.audit.get_users_audit(where_clause, per_page, offset)

            # Prepare response
            response = {
                "data": user_audit if user_audit else [],
                "total_count": total_count if user_audit else 0
            }
            return jsonify(response)

        except Exception:
            print("Error occurred in get_users_audit", flush=True)
            return jsonify({"error in get_users_audit"}), 500


    def get_audit_log(self: "DZLLMAuditManager"):
        """
        Retrieve audit log details, including top users, audit counts, command usage, and regulator usage.

        Returns:
            Response: JSON response containing audit log details.
        """
        try:
            data = request.get_json()
            # Extract filters from the request
            start_date = data.get("start_date")
            end_date = data.get("end_date")
            username_filter = data.get("username", [])
            command_filter = data.get("command", [])
            regulator_filter = data.get("regulator", [])
            lob_filter = data.get("lob",None)

            # Construct WHERE clause
            filters = []
            if start_date and end_date:
                start_date = f"{start_date} 00:00:00"
                end_date = f"{end_date} 23:59:59"
                filters.append(f"timestamp BETWEEN '{start_date}' AND '{end_date}'")
            if username_filter:
                usernames = ", ".join(f"LOWER('{username}')" for username in username_filter)
                filters.append(f"LOWER(username) IN ({usernames})")
            if command_filter:
                commands = ", ".join(f"LOWER('{cmd}')" for cmd in command_filter)
                filters.append(f"LOWER(command) IN ({commands})")
            if regulator_filter:
                regulators = ", ".join(f"LOWER('{reg}')" for reg in regulator_filter)
                filters.append(f"LOWER(regulator) IN ({regulators})")
            if lob_filter:
                lobs = ", ".join(f"LOWER('{lob}')" for lob in lob_filter)
                filters.append(f"LOWER(lob) IN ({lobs})")

            where_clause = "WHERE " + " AND ".join(filters) if filters else ""

            # Fetch data
            top_users = self.audit.get_top_users(where_clause) or []
            audit_counts = self.audit.get_audit_counts(where_clause) or [{"command_count": 0, "regulator_count": 0, "user_count": 0}]
            command_usage = self.audit.get_command_usage(where_clause) or []
            regulator_usage = self.audit.get_regulator_usage(where_clause) or []

            # Build response
            response = {
                "top_users": top_users,
                "audit_counts": audit_counts,
                "command_usage": command_usage,
                "regulator_usage": regulator_usage,
            }

            return jsonify(response)

        except Exception:
            print("Error occurred while fetching audit log", flush=True)
            return jsonify({"Error occurred while fetching audit log"}), 500
