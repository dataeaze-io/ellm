"""Module for Role Based Access Control."""
from __future__ import annotations
import urllib.parse
from backend.functional_blocks.state_db_manager import DZStateDBManager
import json
from dynaconf import Dynaconf
import traceback


get_acl_rule_query = """SELECT * FROM acl_rule;"""
add_acl_rule_query = """INSERT INTO acl_rule (username, role, regulator)
                        VALUES ('{username}', '{role_str}', '{regulator_str}');"""
delete_acl_rule_query = """DELETE FROM acl_rule WHERE acl_id = '{acl_id}';"""
edit_acl_rule_query = """UPDATE acl_rule 
                        SET role = '{role_str}', regulator = '{regulator_str}',username = '{username}'
                        WHERE acl_id = '{acl_id}';"""

get_roles_query = "SELECT role_id,role,description, operations FROM user_roles;"
add_role_query = """
            INSERT INTO user_roles (role, permission, operations,description)
            VALUES ('{role}', '{permission_str}', '{operation_str}','{description}');""" 
delete_role_query = """DELETE FROM user_roles WHERE role_id = '{role_id}';"""
edit_role_query = """ UPDATE user_roles 
            SET permission = '{permission_str}', operations = '{operation_str}',role = '{role}',description='{description}'
            WHERE role_id = '{role_id}';"""



get_regulators_query = "SELECT * FROM regulators;"
add_regulator_query = """
            INSERT INTO regulators (regulator, description, LOB)
            VALUES ('{regulator}', '{description}', '{LOB}');
        """
delete_regulator_query = "DELETE FROM regulators WHERE regulator_id = {regulator_id};"
edit_regulator_query = """
            UPDATE regulators
            SET regulator = '{regulator}', description = '{description}', LOB = '{LOB}'
            WHERE regulator_id = '{regulator_id}';
        """


get_super_admins_query = """
                    SELECT acl_id, username
                    FROM acl_rule
                    WHERE 'Super Admin' = ANY(role);
                """

super_admin_check_query = """
                SELECT COUNT(*)
                FROM acl_rule
                WHERE username = '{username}'
                AND 'Super Admin' = ANY(role);
            """

access_command_query= """SELECT EXISTS (
                SELECT 1 
                FROM acl_rule ar
                JOIN user_roles ur ON ar.role && ARRAY[ur.role]
                WHERE ar.username = '{username}' 
                AND LOWER('{regulator}') = ANY(ARRAY(SELECT LOWER(reg) FROM unnest(ar.regulator) as reg))  -- Case-insensitive comparison
                AND '{command}' = ANY(ur.operations)
                );
            """
permitted_regulators_query = """ SELECT regulator 
                            FROM acl_rule 
                            WHERE username = '{username}' AND role @> '{{"Regulator Admin"}}';
"""

select_regulator_access_query = """SELECT regulator 
                            FROM acl_rule 
                            WHERE username = '{username}'; """
            
class RBACManager:
    def __init__(self, session: dict, cfg: Dynaconf):
        print("in rbac handler...................",flush=True)
        self.session = session
        self.cfg = cfg
        rdbms_name = self.cfg["RDBMS.USER"]["RDBMS_NAME"]
        username = self.cfg["RDBMS.USER"]["USERNAME"]
        password = self.cfg["RDBMS_PASSWORD"]["USER_PASSWORD"]
        host = self.cfg["RDBMS.USER"]["HOST"]
        database_name = self.cfg["RDBMS.USER"]["DATABASE_NAME"]
        encoded_password = urllib.parse.quote_plus(password)

        # Connection URL for the database
        self.RDBMS_USER_MANAGEMENT_URL = f"{rdbms_name}://{username}:{encoded_password}@{host}"
        self.RDBMS_USER_MANAGEMENT_DB = database_name

        # Initialize the database manager
        self.db_manager = DZStateDBManager(self.RDBMS_USER_MANAGEMENT_URL,
                                           self.RDBMS_USER_MANAGEMENT_DB)

    def add_acl_rule(self, username, role, regulator):
        """Add a new ACL rule."""
        print("in acl....",flush=True)
        # Ensure role is formatted as an array
        role = [role] if isinstance(role, str) else role
        regulator = regulator.split(",") if isinstance(regulator, str) else regulator

        # Convert role and regulator to the correct SQL array format
        role_str = json.dumps(role).replace('[', '{').replace(']', '}')
        regulator_str = json.dumps(regulator).replace('[', '{').replace(']', '}')

        # Prepare the query using the formatted strings
        query = add_acl_rule_query.format(username=username, role_str=role_str, regulator_str=regulator_str)
        print("query.......",query,flush=True)

        # Execute the query to insert the ACL rule
        result = self.db_manager.execute_query(query)
        return result

    
    def get_operations(self):
        operations=["action","changes","compliance", "references","question","circularqa","upload_doc","circular"]
        return operations

    def get_acl_rules(self):
        """Retrieve all ACL rules."""
        rules = self.db_manager.execute_query(get_acl_rule_query)
        result = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in rules]
        return result

    def delete_acl_rule(self, acl_id):
        """Delete an ACL rule."""
        query = delete_acl_rule_query.format(acl_id=acl_id)
        result = self.db_manager.execute_query(query)
        return result

    def edit_acl_rule(self, acl_id, username, role, regulator):
        """Edit an existing ACL rule."""
        # Ensure role is formatted as an array
        role = [role] if isinstance(role, str) else role
        regulator = regulator.split(",") if isinstance(regulator, str) else regulator
        role_str = json.dumps(role).replace('[', '{').replace(']', '}')
        regulator_str = json.dumps(regulator).replace('[', '{').replace(']', '}')

        # Prepare the query using the formatted strings
        query = edit_acl_rule_query.format(
            acl_id=acl_id, 
            username=username, 
            role_str=role_str, 
            regulator_str=regulator_str
        )

        # Execute the query to update the ACL rule
        result = self.db_manager.execute_query(query)
        return result


    def get_roles(self):
        """Retrieve all roles."""
        # roles = [row[0] for row in self.db_manager.execute_query(get_roles_query)]
        result = self.db_manager.execute_query(get_roles_query)
        roles = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in result]
        return roles

    def add_role(self, role, operation,description):
        """Add a new role."""
        operation = operation.split(",") if isinstance(operation, str) else operation
        if 'upload_doc' in operation:
            permission = ['read', 'write']
        else:
            permission = ['read']
            
        permission = [permission] if isinstance(permission, str) else permission
        permission_str = json.dumps(permission).replace('[', '{').replace(']', '}')
        operation_str = json.dumps(operation).replace('[', '{').replace(']', '}')
        # query = f"""
        #     INSERT INTO public.user_roles (role, permission, operations)
        #     VALUES ('{role}', '{permission_str}', '{operation_str}');
        # """
        query = add_role_query.format(role=role,permission_str=permission_str,operation_str=operation_str,description=description)
        result = self.db_manager.execute_query(query)

        return result


    def delete_role(self, role_id):
        """Delete a role."""
        query = delete_role_query.format(role_id=role_id)
        result = self.db_manager.execute_query(query)
        return result

    def edit_role(self, role_id,role, description,operation):
        """Edit an existing role."""
        # Ensure permission and operation are lists
        operation = operation.split(",") if isinstance(operation, str) else operation
        
        if 'upload_doc' in operation:
            permission = ['read', 'write']
        else:
            permission = ['read']
            
        permission = [permission] if isinstance(permission, str) else permission
        permission_str = json.dumps(permission).replace('[', '{').replace(']', '}') if permission else '{}'
        operation_str = json.dumps(operation).replace('[', '{').replace(']', '}') if operation else '{}'
        query = edit_role_query.format(role=role,permission_str=permission_str,operation_str=operation_str,description=description,role_id=role_id)
        result = self.db_manager.execute_query(query)
        return result
    
    def get_regulators(self) -> list[dict]:
        """Retrieve all regulators.

        Returns:
            list[dict]: A list of dictionaries representing regulators.
        """
        try:
            result = self.db_manager.execute_query(get_regulators_query)
            regulators = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in result]
            return regulators
        except Exception:
            return []

    
    def add_regulator(self, regulator: str, description: str, LOB: str) -> dict:
        """Add a new regulator.

        Args:
            regulator (str): The name of the regulator.
            description (str): A description of the regulator.
            LOB (str): The line of business associated with the regulator.

        Returns:
            dict: The result of the database operation.
        """
        try:
            formatted_description = description.replace("'", "''")
            query = add_regulator_query.format(regulator=regulator, description=formatted_description, LOB=LOB)
            result = self.db_manager.execute_query(query)
            if result:  # Check if the result is valid
                return {"message": "Regulator added successfully"}
            else:
                return {"error": "Failed to add regulator"}
        except Exception as e:
            print(f"Exception: {str(e)}", flush=True)
            return {"error": "Failed to add regulator"}
    
    def edit_regulator(self, regulator_id: str, regulator: str, description: str, LOB: str) -> dict:
        """Edit an existing regulator.

        Args:
            regulator_id (str): The ID of the regulator to edit.
            regulator (str): The new name of the regulator.
            description (str): The new description of the regulator.
            LOB (str): The new line of business associated with the regulator.

        Returns:
            dict: The result of the database operation.
        """
        try:
            query = edit_regulator_query.format(regulator_id=regulator_id, regulator=regulator, description=description, LOB=LOB)
            result = self.db_manager.execute_query(query)
            return result
        except Exception:
            return {"error": "Failed to edit regulator"}

    def delete_regulator(self, regulator_id: str) -> dict:
        """Delete a regulator.

        Args:
            regulator_id (str): The ID of the regulator to be deleted.

        Returns:
            dict: The result of the database operation.
        """
        try:
            query = delete_regulator_query.format(regulator_id=regulator_id)
            result = self.db_manager.execute_query(query)
            return result
        except Exception:
            return {"error": "Failed to delete regulator"}
        
    def check_super_admin(self):
        # login_type = self.session.get("login_type")
        
        username = self.session.get("email", "UNKNOWN")

        # Validate the username
        if not username:
            print("Username is empty, returning False", flush=True)
            return False
        query = super_admin_check_query.format(username=username)        
        result = self.db_manager.execute_query(query)
        return result


    def get_super_admins(self):
        # Execute the query and store the result in `result`
        result = self.db_manager.execute_query(get_super_admins_query)
        
        # Create a list of dictionaries from the result
        super_admins = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in result]
        
        return super_admins
    
    def add_super_admin(self,username):
        role = "Super Admin"
        regulator =  "Full Access"
        result= self.add_acl_rule(username,role,regulator)
        return result
    
    def edit_super_admin(self,user_id,username):
        role = "Super Admin"
        regulator =  "Full Access"
        result= self.edit_acl_rule(user_id,username,role,regulator)
        return result
    
    def delete_super_admin(self,user_id):
        result= self.delete_acl_rule(user_id)
        return result
        

    # def check_access(self, command: str) -> bool:
    #     """Check if the given username has access to the specified resource type and resource name."""
    #     try:
    #         # Determine the username based on the login type
    #         login_type = self.session.get("login_type")
    #         if login_type == "Google":
    #             username = self.session.get("profile", {}).get("email", "")
    #         elif login_type == "Microsoft":
    #             username = self.session.get("profile", {}).get("userPrincipalName", "")
    #         else:
    #             print("Login type not recognized.", flush=True)
    #             return False

    #         # Validate the username
    #         if not username:
    #             print("Username not found.", flush=True)
    #             return False

    #         # Get resource_name and validate
    #         resource_name = self.session.get("topics") or ["rbi"]
    #         if not resource_name or (isinstance(resource_name, list) and not resource_name):
    #             print("Resource name is not available.", flush=True)
    #             return False

    #         # Use the first resource name if it's a list
    #         if isinstance(resource_name, list):
    #             resource_name = resource_name[0].lower()
    #         resource_type = 'regulator'  # Assuming 'regulator' is the type

    #         # Prepare and execute the query with manual string formatting
    #         qq
    #         """
    #         print("Executing query:", query, flush=True)
    #         result = self.db_manager.execute_query(query)  # Only pass the query

    #         # Check if result is not empty and process it
    #         if result and result[0][0]:  # Access the boolean value correctly
    #             print("Access granted...", flush=True)
    #             return True  # Access is granted

    #         print("Access denied...", flush=True)
    #         return False 

    #     except Exception as e:
    #         print(f"Error checking access: {e}", flush=True)
    #         return False


    def permitted_regulators(self):
        username = self.session.get("email", "UNKNOWN")
        # Validate the username
        if not username:
            print("Username is empty", flush=True)
            return False
        print(f"Username: {username}", flush=True)
        query = super_admin_check_query.format(username=username)
        super_admin_result = self.db_manager.execute_query(query)
        print(f"Super admin result: {super_admin_result}", flush=True)
        if super_admin_result and super_admin_result[0][0] > 0:
            all_regulators_query = "SELECT regulator FROM regulators;"
            result = self.db_manager.execute_query(all_regulators_query)
            print("in super admin......permitted...",result,flush=True)
            regulators = [row[0] for row in result]
            print("regulators...",regulators,flush=True)
        else:
            query = permitted_regulators_query.format(username=username)
            print(query,flush=True)
            result = self.db_manager.execute_query(query)
            print("in normal user......permitted...",result,flush=True)
            formatted_regulators = [reg for sublist in result for reg in sublist]
            regulators = [reg for sublist in formatted_regulators for reg in sublist]
            print("regulators...",regulators,flush=True)
        # return regulators
        filtered_regulators = [reg for reg in regulators if reg.lower() not in ['rbi', 'sebi']]
        print("Filtered regulators...", filtered_regulators, flush=True)
    
        return filtered_regulators
    
    def select_regulator_access(self):
        username = self.session.get("email", "UNKNOWN")
        # Validate the username
        if not username:
            print("Username is empty", flush=True)
            return False
        
        print(f"Username: {username}", flush=True)
        query = super_admin_check_query.format(username=username)
        super_admin_result = self.db_manager.execute_query(query)
        print(f"Super admin result: {super_admin_result}", flush=True)
        
        # If the user is a super admin, fetch all regulators
        if super_admin_result and super_admin_result[0][0] > 0:
            all_regulators_query = "SELECT regulator FROM regulators;"
            result = self.db_manager.execute_query(all_regulators_query)
            regulators = [row[0] for row in result]
            print("result...", regulators, flush=True)
        
        # If the user is not a super admin, fetch specific regulators
        else:
            query = select_regulator_access_query.format(username=username)
            print(query, flush=True)
            result = self.db_manager.execute_query(query)
            print("result....", result, flush=True)
            # Flatten the result into a single list
            formatted_regulators = [reg for sublist in result for reg in sublist]
            regulators = [reg for sublist in formatted_regulators for reg in sublist]
            print("result...", regulators, flush=True)
                 
        response_data = {"regulators": regulators}
        print("regulators...", response_data, flush=True)
        return response_data
        
 
    def check_access(self, command: str) -> bool:
        """Check if the given username has access to the specified command for the given regulator."""
        try:
            username = self.session.get("email", "UNKNOWN")
            # Validate the username
            if not username:
                print("Username is empty", flush=True)
                return False
            print(f"Username: {username}", flush=True)       
            query = super_admin_check_query.format(username=username)
            super_admin_result = self.db_manager.execute_query(query)
            print(f"Super admin result: {super_admin_result}", flush=True)
            
            if super_admin_result and super_admin_result[0][0] > 0:
                print("Access granted: Super admin.", flush=True)
                return True  # Grant access directly if user is a super admin
            
            # Get regulator from the session and validate
            regulator = self.session.get("topics") or ["rbi"]  # Default to 'rbi'
            if isinstance(regulator, list):
                regulator = regulator[0].lower() if regulator else "rbi"
            else:
                regulator = regulator.lower()
            print(f"Regulator: {regulator}", flush=True)
            
            if not regulator:
                print("Regulator is not available.", flush=True)
                return False
            
            query =access_command_query.format(username=username,regulator=regulator,command=command)
            print(f"Executing query: {query}", flush=True)
            result = self.db_manager.execute_query(query)
            print(f"Query result: {result}", flush=True)
            
            if result and result[0][0]:
                print("Access granted...", flush=True)
                return True  # Access is granted
            
            print("Access denied...", flush=True)
            return False
        except Exception as e:
            error_message = f"Failed to check access: {str(e)}"
            print(error_message, flush=True)
            print("Traceback:", traceback.format_exc(), flush=True)
            return False