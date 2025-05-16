"""Module description: LLMAuditManagerHandler."""


from dynaconf import Dynaconf
import traceback
import inspect
import json
from typing import List, Tuple, Dict, Any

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
audit_query = """
    INSERT INTO user_audit (username, regulator, command, parameter,timestamp)
    VALUES ('{username}', '{regulator}', '{command}','{parameter}', NOW())
"""
get_user_audit_query = """
            WITH filtered_invitations AS (
                SELECT DISTINCT invitee_email, lob
                FROM user_invitations
                {lob_condition}
            ),
            filtered_audit AS (
                SELECT ua.*
                FROM user_audit ua
                INNER JOIN filtered_invitations fi ON ua.username = fi.invitee_email
                {where_clause}
            ),
            total_logs AS (
                SELECT COUNT(*) AS total_count
                FROM filtered_audit
            )
            SELECT 
                fa.*,
                fi.lob,
                tl.total_count
            FROM filtered_audit fa
            LEFT JOIN filtered_invitations fi ON fa.username = fi.invitee_email
            CROSS JOIN total_logs tl
            ORDER BY fa.timestamp DESC
            LIMIT {per_page} OFFSET {offset};
        """
get_top_user_query = """
            WITH filtered_invitations AS (
                SELECT DISTINCT invitee_email
                FROM user_invitations
                {lob_condition}
            ),
            filtered_audit AS (
                SELECT ua.*
                FROM user_audit ua
                INNER JOIN filtered_invitations fi ON ua.username = fi.invitee_email
                {where_clause}
            )
            SELECT 
                username,
                COUNT(command) AS command_count,
                ARRAY_AGG(DISTINCT regulator) AS regulators
            FROM filtered_audit
            GROUP BY username
            ORDER BY command_count DESC
            LIMIT 5;
        """  
get_counts_query = """
            WITH filtered_invitations AS (
                SELECT DISTINCT invitee_email
                FROM user_invitations
                {lob_condition}
            ),
            filtered_audit AS (
                SELECT ua.*
                FROM user_audit ua
                INNER JOIN filtered_invitations fi ON ua.username = fi.invitee_email
                {where_clause}
            )
            SELECT 
                COUNT(DISTINCT command) AS command_count,
                COUNT(DISTINCT regulator) AS regulator_count,
                COUNT(DISTINCT username) AS user_count
            FROM filtered_audit;
        """   
get_command_usage_query = """
            WITH filtered_invitations AS (
                SELECT DISTINCT invitee_email
                FROM user_invitations
                {lob_condition}
            ),
            filtered_audit AS (
                SELECT ua.*
                FROM user_audit ua
                INNER JOIN filtered_invitations fi ON ua.username = fi.invitee_email
                {where_clause}
            )
            SELECT 
                command,
                COUNT(*) AS usage_count
            FROM filtered_audit
            GROUP BY command
            ORDER BY usage_count DESC;
        """
get_regulator_usage_query = """
            WITH filtered_invitations AS (
                SELECT DISTINCT invitee_email
                FROM user_invitations
                {lob_condition}
            ),
            filtered_audit AS (
                SELECT ua.*
                FROM user_audit ua
                INNER JOIN filtered_invitations fi ON ua.username = fi.invitee_email
                {where_clause}
            )
            SELECT 
                regulator,
                COUNT(*) AS usage_count
            FROM filtered_audit
            GROUP BY regulator
            ORDER BY usage_count DESC;
        """
total_log_count_query = """select count(*) from user_audit;"""


class DZLLMAuditManagerHandler:
    """Handles auditing operations for user actions and logins."""

    def __init__(self: "DZLLMAuditManagerHandler", cfg: Dynaconf,user_db: str,session:dict) -> None:
        """Initialize the LLMAuditManagerHandler.

        Parameters
        ----------
        cfg : dict
            Configuration dictionary containing RDBMS information.

        """
        self.user_db=user_db
        self.session=session
        self.cfg = cfg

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
        self.user_db.execute_query(insert_query)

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
        existing_user = self.user_db.execute_query(check_query)

        if not existing_user:
            insert_query = audit_record_insert_query.format(login_type=login_type,
                                                            login_username=login_username,
                                                            login_date_ts=login_date_ts)
            self.user_db.execute_query(insert_query)
            
    def audit_access(self: "DZLLMAuditManagerHandler", parameter: Any, use_function_name_as_class_name: bool = False) -> bool:
        """
        Log the user's access attempt to the audit table.

        Args:
            parameter (Any): The parameter to log in the audit table.
            use_function_name_as_class_name (bool): If True, use the function name as the class name.

        Returns:
            bool: True if the audit logging is successful, False otherwise.
        """
        try:
            # Convert parameter to string if needed
            if not isinstance(parameter, str):
                try:
                    parameter_str = json.dumps(parameter)
                except Exception as e:
                    print(f"Failed to convert parameter to JSON: {e}", flush=True)
                    parameter_str = str(parameter)
            else:
                parameter_str = parameter

            # Get username from session
            username = self.session.get("email")
            if not username:
                print("Username is empty", flush=True)
                return False
            print(f"Username: {username}", flush=True)

            # Get regulator from session, defaulting to 'rbi'
            regulator = self.session.get("topics") or ["rbi"]
            if isinstance(regulator, list):
                regulator = regulator[0].lower() if regulator else "rbi"
            else:
                regulator = regulator.lower()

            if not regulator:
                print("Regulator is not available.", flush=True)
                return False

            caller_frame = inspect.stack()[2]
            class_name = None
            caller_name = caller_frame.function  # Function name from the stack

            # Determine the class name if available
            if "self" in caller_frame.frame.f_locals:
                class_name = type(caller_frame.frame.f_locals["self"]).__name__.lower()

            # Logic to use function name or class name
            caller_identifier = (
                caller_name if use_function_name_as_class_name else class_name
            )
            
            if not self.check_count(caller_identifier):
                print(f"Usage limit exceeded for command: {caller_identifier}", flush=True)
                return False
            
            # Construct the audit query
            query = audit_query.format(
                username=username,
                regulator=regulator,
                command=caller_identifier,
                parameter=parameter_str,
            )
            result = self.user_db.execute_query(query)
            return result  # Return the result of the audit log
        except Exception:
            error_message = "Failed to audit access"
            print(error_message, flush=True)
            print("Traceback:", traceback.format_exc(), flush=True)
            return False
        
    # def check_count(self, caller_identifier: str) -> bool:
    #     """
    #     Checks if the number of times a command has been executed is below the plan limit.

    #     Args:
    #         caller_identifier (str): The command to check, e.g., 'checklist', 'question'.

    #     Returns:
    #         bool: True if the usage is under the plan limit, False otherwise.
    #     """
    #     try:
    #         # Fetch the count of times the command has been executed
    #         query = f"SELECT COUNT(*) FROM user_audit WHERE command = '{caller_identifier}'"
    #         result = self.user_db.execute_query(query)
    #         usage_count = result[0][0] if result else 0
            
    #         if self.cfg.get("PLAN", "False") == "True":
    #             # Get the allowed usage limit from config
    #             plan_limit = self.cfg["BASIC_PLAN_COUNT"].get(caller_identifier)

    #             if plan_limit is None:
    #                 raise ValueError(f"No plan limit found for command '{caller_identifier}'")

    #             # Compare usage against limit
    #             return usage_count < plan_limit

    #     except Exception as e:
    #         print(f"Error checking command count: {e}")
    #         return False
    
    def check_count(self, caller_identifier: str) -> bool:
        """
        Checks if the number of times a command has been executed is below the plan limit.

        Args:
            caller_identifier (str): The command to check, e.g., 'checklist', 'question'.

        Returns:
            bool: True if the usage is under the plan limit or if plan is disabled, False otherwise.
        """
        try:
            # Bypass check if PLAN is disabled
            if self.cfg.get("PLAN", "False") != "True":
                return True

            # Fetch the count of times the command has been executed
            query = f"SELECT COUNT(*) FROM user_audit WHERE command = '{caller_identifier}'"
            result = self.user_db.execute_query(query)
            usage_count = result[0][0] if result else 0

            # Get the allowed usage limit from config
            plan_limit = self.cfg["BASIC_PLAN_COUNT"].get(caller_identifier)
            if plan_limit is None:
                raise ValueError(f"No plan limit found for command '{caller_identifier}'")

            return usage_count < plan_limit

        except Exception as e:
            print(f"Error checking command count: {e}", flush=True)
            return False



    def process_where_clause(self, where_clause: str) -> Tuple[str, str]:
        """Helper method to process where clause and extract LOB conditions.
        
        Args:
            where_clause (str): Original WHERE clause
            
        Returns:
            Tuple[str, str]: Processed where clause and LOB condition
        """
        lob_condition = ""
        if "LOWER(lob) IN" in where_clause:
            conditions = where_clause.replace("WHERE ", "").split(" AND ")
            lob_conditions = [c for c in conditions if "LOWER(lob) IN" in c]
            where_conditions = [c for c in conditions if "LOWER(lob) IN" not in c]
            
            if lob_conditions:
                lob_condition = f"WHERE {lob_conditions[0]}"
                where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
                
        return where_clause, lob_condition

    def get_users_audit(self: "DZLLMAuditManagerHandler", where_clause: str, per_page: int, offset: int) -> Tuple[List[Dict[str, Any]], int]:
        """
        Fetch user audit logs with pagination.

        Args:
            where_clause (str): SQL WHERE clause to filter logs.
            per_page (int): Number of logs per page.
            offset (int): Offset for pagination.

        Returns:
            Tuple[List[Dict[str, Any]], int]: A list of audit log dictionaries and the total count of logs.
        """
        where_clause, lob_condition = self.process_where_clause(where_clause)
        query = get_user_audit_query.format(where_clause=where_clause,per_page=per_page,offset=offset,lob_condition=lob_condition)
        # Execute the query
        result = self.user_db.execute_query(query)

        if isinstance(result, list):
            # Convert query result rows to dictionaries
            user_audit_data = [r._asdict() for r in result]
            # Extract total count (assuming it's the same for all rows)
            total_count = user_audit_data[0]['total_count'] if user_audit_data else 0
        else:
            user_audit_data = []
            total_count = 0
        return user_audit_data, total_count

    def get_top_users(self: "DZLLMAuditManagerHandler", where_clause: str) -> List[Dict[str, Any]]:
        """
        Fetch the top 5 users based on command usage.

        Args:
            where_clause (str): SQL WHERE clause to filter logs.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing top users and their command usage.
        """
        where_clause, lob_condition = self.process_where_clause(where_clause)    
        query = get_top_user_query.format(where_clause=where_clause,lob_condition=lob_condition)
        result = self.user_db.execute_query(query)
        if isinstance(result, list):
            # If result is a list of Row objects, convert each Row to a dictionary
            top_users = [r._asdict() for r in result]
        else:
            top_users = []
        return top_users

    def get_audit_counts(self: "DZLLMAuditManagerHandler", where_clause: str) -> List[Dict[str, int]]:
        """
        Fetch counts of commands, regulators, and users from the audit table.

        Args:
            where_clause (str): SQL WHERE clause to filter logs.

        Returns:
            List[Dict[str, int]]: A list containing a dictionary with counts of commands, regulators, and users.
        """
        where_clause, lob_condition = self.process_where_clause(where_clause)
        query = get_counts_query.format(where_clause=where_clause,lob_condition=lob_condition)
        result = self.user_db.execute_query(query)

        if isinstance(result, list) and result:
            audit_counts = [r._asdict() for r in result]
        else:
            audit_counts = [{"command_count": 0, "regulator_count": 0, "user_count": 0}]
        return audit_counts

    def get_command_usage(self: "DZLLMAuditManagerHandler", where_clause: str) -> List[Dict[str, Any]]:
        """
        Fetch command usage statistics from the audit table.

        Args:
            where_clause (str): SQL WHERE clause to filter logs.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing commands and their usage counts.
        """
        where_clause, lob_condition = self.process_where_clause(where_clause)   
        # Execute the query
        query = get_command_usage_query.format(where_clause=where_clause,lob_condition=lob_condition,)
        result = self.user_db.execute_query(query)   

        if isinstance(result, list) and result:
            command_usage = [r._asdict() for r in result]
        else:
            command_usage = []  # Return an empty list if no results are found
        return command_usage

    def get_regulator_usage(self: "DZLLMAuditManagerHandler", where_clause: str) -> List[Dict[str, Any]]:
        """
        Fetch regulator usage statistics from the audit table.

        Args:
            where_clause (str): SQL WHERE clause to filter logs.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing regulators and their usage counts.
        """
        where_clause, lob_condition = self.process_where_clause(where_clause)
        # Execute the query
        query = get_regulator_usage_query.format(where_clause=where_clause,lob_condition=lob_condition,)
        result = self.user_db.execute_query(query) 

        if isinstance(result, list):
            # If result is a list of Row objects, convert each Row to a dictionary
            regulator_wise_usage = [r._asdict() for r in result]
        else:
            regulator_wise_usage = []
        return regulator_wise_usage

    def total_log_count(self: "DZLLMAuditManagerHandler") -> int:
        """
        Fetch the total number of logs in the audit table.

        Returns:
            int: Total number of logs.
        """
        result = self.user_db.execute_query(total_log_count_query) 
        return result





        
        
