"""Module for Role Based Access Control."""
from __future__ import annotations
import json
from dynaconf import Dynaconf
import traceback
from sqlmodel import Session, text
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


get_acl_rule_query = "SELECT * FROM acl_rule;"
add_acl_rule_query = """INSERT INTO acl_rule (username, role, regulator, lob)
                        VALUES (:username, :role_str, :regulator_str, :lob);"""
update_acl_rule_query = """UPDATE acl_rule
                           SET regulator = (
                               SELECT ARRAY(
                                   SELECT DISTINCT unnest(regulator || :regulator_str::text[])
                               )
                           )
                           WHERE LOWER(username) = LOWER(:username) AND role = :role_str;"""
delete_acl_rule_query = "DELETE FROM acl_rule WHERE acl_id = :acl_id;"
delete_acl_rule_by_username_query = "DELETE FROM acl_rule WHERE LOWER(username) = LOWER(:username);"
edit_acl_rule_query = """UPDATE acl_rule 
                        SET role = :role_str, regulator = :regulator_str, username = :username
                        WHERE acl_id = :acl_id;"""

get_roles_query = "SELECT role_id, role, description, operations FROM user_roles;"
add_role_query = """INSERT INTO user_roles (role, permission, operations, description)
                    VALUES (:role, :permission_str, :operation_str, :description);"""
delete_role_query = "DELETE FROM user_roles WHERE role_id = :role_id;"
edit_role_query = """UPDATE user_roles 
                     SET permission = :permission_str, operations = :operation_str, 
                         role = :role, description = :description
                     WHERE role_id = :role_id;"""

check_add_acl = """SELECT username, role FROM acl_rule 
                   WHERE LOWER(username) = LOWER(:username) AND role = :role_str;"""

get_regulators_query = "SELECT * FROM regulators;"
add_regulator_query = """INSERT INTO regulators (regulator, description, LOB)
                         VALUES (:regulator, :description, :LOB);"""
delete_regulator_query = "DELETE FROM regulators WHERE regulator_id = :regulator_id;"
get_regulator_name_query = "SELECT regulator FROM regulators WHERE regulator_id = :regulator_id;"
update_acl_rule_query_in_regulator = """UPDATE acl_rule
                                         SET regulator = array_remove(regulator, :regulator_name)
                                         WHERE :regulator_name = ANY (regulator);"""
edit_regulator_query = """UPDATE regulators
                          SET regulator = :regulator, description = :description, LOB = :LOB
                          WHERE regulator_id = :regulator_id;"""

get_super_admins_query = """SELECT acl_id, username, lob
                            FROM acl_rule
                            WHERE 'Super Admin' = ANY(role);"""

super_admin_check_query = """SELECT COUNT(*)
                              FROM acl_rule
                              WHERE LOWER(username) = LOWER(:username)
                              AND 'Super Admin' = ANY(role);"""
            
access_command_query = """SELECT EXISTS (
                           SELECT 1 
                           FROM acl_rule ar
                           JOIN user_roles ur ON ar.role && ARRAY[ur.role]
                           WHERE LOWER(ar.username) = LOWER(:username) 
                           AND LOWER(:regulator) = ANY(ARRAY(SELECT LOWER(reg) FROM unnest(ar.regulator) as reg))
                           AND :command = ANY(ur.operations)
                          );"""
access_webpage_query = """SELECT EXISTS (
                           SELECT 1 
                           FROM acl_rule ar
                           JOIN user_roles ur ON ar.role && ARRAY[ur.role]
                           WHERE LOWER(ar.username) = LOWER(:safe_username)
                           AND LOWER(:command) = ANY(
                               ARRAY(SELECT LOWER(op) FROM unnest(ur.operations) AS op)
                           )
                          );"""
permitted_regulators_query = """SELECT regulator 
                                FROM acl_rule 
                                WHERE LOWER(username) = LOWER(:username) AND role @> '{{"Regulator Admin"}}';"""

select_regulator_access_query = """SELECT DISTINCT regulator 
                                  FROM acl_rule 
                                  WHERE LOWER(username) = LOWER(:username);"""

get_user_firstname_query = """SELECT firstname, lastname FROM cfg_users WHERE
                             LOWER(user_name) = LOWER(:user_name)"""
 
check_duplicate_role_query = """SELECT role_id
                               FROM user_roles
                               WHERE LOWER(role) = LOWER(:role);"""       

check_duplicate_regulator_query = """SELECT regulator_id FROM regulators 
                                    WHERE LOWER(regulator) = LOWER(:regulator);"""         

lob_query = """SELECT lob 
              FROM acl_rule 
              WHERE LOWER(username) = LOWER(:username);"""

get_reader_access_regulators = """SELECT DISTINCT regulator 
                                 FROM acl_rule 
                                 WHERE LOWER(username) = LOWER(:username) 
                                 AND 'Regulator Reader' = ANY(role);"""

existing_regulator_count_query = "SELECT COUNT(*) FROM regulators;"

check_audit_admin_query = """SELECT COUNT(*)
                            FROM acl_rule
                            WHERE LOWER(username) = LOWER(:username)
                            AND 'Audit Admin' = ANY(role);"""

verify_acl_rule_query = """
            SELECT EXISTS (
                SELECT 1 
                FROM acl_rule 
                WHERE LOWER(username) = LOWER(:username) 
                AND :regulator = ANY(regulator)
            );
        """

check_billing_admin_query = """
    SELECT COUNT(*)
                FROM acl_rule
                WHERE LOWER(username) = LOWER('{username}')
                AND 'Billing Admin' = ANY(role);
        """

get_token_limit_query = """
SELECT token_limit, max_token_value FROM token_limit_config LIMIT 1;
"""

update_token_limit_query = """
UPDATE token_limit_config SET token_limit = {new_limit};
"""

get_total_output_tokens_query = """
SELECT COALESCE(SUM(output), 0) AS total_output_tokens FROM doctoken;
"""
class RBACManager:
    def __init__(self: "RBACManager", session: dict, user_db: str, cfg: Dynaconf,text_db:str):
        self.session = session
        self.user_db = user_db
        self.cfg = cfg
        self.text_db = text_db
       
    
    def get_user_firstname(self:"RBACManager"):
        """
        Retrieves the first and last name of a user based on their email address stored in the session.

        This method constructs a query using the user's email, executes it against the database, 
        and returns a dictionary containing the user's first and last names.

        Returns:
            dict: A dictionary containing the 'firstname' and 'lastname' of the user, or None if no result is found.
        """
        user_name = self.session.get("email", " ")
        params = {"user_name": user_name}
        result = self.user_db.execute_query(get_user_firstname_query, params)
        if result:
            firstname, lastname = result[0]
            # Convert the Row object to a dictionary or extract the required fields
            return {
                "firstname": firstname[0].upper() + firstname[1:],
                "lastname": lastname[0].upper() + lastname[1:]
            }
        return None
    
    def add_acl_rule(self: "RBACManager", username: str, role: str | list[str], regulator: str | list[str], lob=None) -> dict:
        """Add a new ACL rule.

        Args:
            username (str): The username to associate with the ACL rule.
            role (str | list[str]): The role or roles to assign.
            regulator (str | list[str]): The regulator(s) to assign.
            lob (str, optional): Line of business. Defaults to None.

        Returns:
            dict: The result of the database operation or a message indicating the status.
        """
        # Ensure role is formatted as an array
        role = [role] if isinstance(role, str) else role
        regulator = regulator.split(",") if isinstance(regulator, str) else regulator

        # Check if user is already a super admin
        params = {"username": username}
        super_admin_result = self.user_db.execute_query(super_admin_check_query, params)
        logger.bind(phase="application").info(f"Super admin result: {super_admin_result}")

        if super_admin_result and len(super_admin_result) > 0 and super_admin_result[0][0] > 0:
            return {"message": "User already has full access."}

        # Convert role and regulator to the correct SQL array format
        role_str = json.dumps(role).replace('[', '{').replace(']', '}')
        regulator_str = json.dumps(regulator).replace('[', '{').replace(']', '}')
        
        # Check if user already exists with this role
        check_params = {"username": username, "role_str": role_str}
        result = self.user_db.execute_query(check_add_acl, check_params)

        if result and len(result) > 0:
            update_params = {
                "username": username,
                "role_str": role_str,
                "regulator_str": regulator_str
            }
            result = self.user_db.execute_query(update_acl_rule_query, update_params)
        else:
            # Add new user
            add_params = {
                "username": username,
                "role_str": role_str,
                "regulator_str": regulator_str,
                "lob": lob
            }
            result = self.user_db.execute_query(add_acl_rule_query, add_params)
        
        return result

    def get_acl_rules(self:"RBACManager")-> list[dict]:
        """Retrieve all ACL rules.

        Returns:
            list[dict]: A list of dictionaries representing ACL rules.
        """
        rules = self.user_db.execute_query(get_acl_rule_query)
        result = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in rules]
        return result

    def delete_acl_rule(self:"RBACManager", acl_id: str) -> dict:
        """Delete an ACL rule.

        Args:
            acl_id (str): The ID of the ACL rule to delete.

        Returns:
            dict: The result of the database operation.
        """
        params = {"acl_id": acl_id}
        result = self.user_db.execute_query(delete_acl_rule_query, params)
        return result
    
    def delete_acl_rule_by_username(self: "RBACManager", username: str) -> dict:
        """Delete an ACL rule by the associated username (email).

        Args:
            username (str): The username (email) associated with the ACL rule.

        Returns:
            dict: The result of the database operation.
        """
        params = {"username": username}
        result = self.user_db.execute_query(delete_acl_rule_by_username_query, params)
        return result

    def edit_acl_rule(self:"RBACManager", acl_id: int, username: str, role: str | list[str], regulator: str | list[str]) -> dict:
        """Edit an existing ACL rule.

        Args:
            acl_id (str): The ID of the ACL rule to edit.
            username (str): The username associated with the ACL rule.
            role (str | list[str]): The role or roles to assign.
            regulator (str | list[str]): The regulator(s) to assign.

        Returns:
            dict: The result of the database operation.
        """
        # Ensure role is formatted as an array
        role = [role] if isinstance(role, str) else role
        regulator = regulator.split(",") if isinstance(regulator, str) else regulator
        role_str = json.dumps(role).replace('[', '{').replace(']', '}')
        regulator_str = json.dumps(regulator).replace('[', '{').replace(']', '}')

        # Prepare the parameters
        params = {
            "acl_id": acl_id, 
            "username": username, 
            "role_str": role_str, 
            "regulator_str": regulator_str
        }

        # Execute the query to update the ACL rule
        result = self.user_db.execute_query(edit_acl_rule_query, params)
        return result


    def get_roles(self:"RBACManager") -> list[dict]:
        """Retrieve all roles.

        Returns:
            list[dict]: A list of dictionaries representing roles.
        """
        # roles = [row[0] for row in self.db_manager.execute_query(get_roles_query)]
        result = self.user_db.execute_query(get_roles_query)
        roles = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in result]
        return roles

    def add_role(self:"RBACManager", role: str, operation: str | list[str], description: str) -> dict:
        """Add a new role.

        Args:
            role (str): The name of the role.
            operation (str | list[str]): The operations allowed for this role.
            description (str): A description of the role.

        Returns:
            dict: The result of the database operation.
        """
        # Check for duplicate role
        params = {"role": role}
        role_exist = self.user_db.execute_query(check_duplicate_role_query, params)
        if role_exist:
            return {"error": "Duplicate role entry. Role must be unique."}
            
        operation = operation.split(",") if isinstance(operation, str) else operation
        if 'upload_docs' in operation:
            permission = ['read', 'write']
        else:
            permission = ['read']
            
        permission = [permission] if isinstance(permission, str) else permission
        permission_str = json.dumps(permission).replace('[', '{').replace(']', '}')
        operation_str = json.dumps(operation).replace('[', '{').replace(']', '}')
        
        # Add the new role
        add_params = {
            "role": role,
            "permission_str": permission_str,
            "operation_str": operation_str,
            "description": description
        }
        result = self.user_db.execute_query(add_role_query, add_params)

        return result

    def delete_role(self: "RBACManager", role_id: int) -> dict:
        """Delete a role.

        Args:
            role_id (str): The ID of the role to delete.

        Returns:
            dict: The result of the database operation.
        """
        params = {"role_id": role_id}
        result = self.user_db.execute_query(delete_role_query, params)
        return result

    def edit_role(self:"RBACManager", role_id:int,role: str, description: str, operation: str | list[str]) -> dict:
        """
        Edit an existing role.

        Args:
            self (RBACManager): Instance of the RBACManager class.
            role_id (int): The ID of the role to be edited.
            role (str): The name of the role.
            description (str): A description of the role.
            operation (str | list[str]): The operation(s) to assign to the role.

        Returns:
            dict: The result of the database operation.
        """
        # Ensure permission and operation are lists
        operation = operation.split(",") if isinstance(operation, str) else operation
        
        if 'upload_docs' in operation:
            permission = ['read', 'write']
        else:
            permission = ['read']
            
        permission = [permission] if isinstance(permission, str) else permission
        permission_str = json.dumps(permission).replace('[', '{').replace(']', '}') if permission else '{}'
        operation_str = json.dumps(operation).replace('[', '{').replace(']', '}') if operation else '{}'
        
        params = {
            "role": role,
            "permission_str": permission_str,
            "operation_str": operation_str,
            "description": description,
            "role_id": role_id
        }
        result = self.user_db.execute_query(edit_role_query, params)
        return result
    
    def get_regulators(self: "RBACManager") -> list[dict]:
        """
        Retrieve all regulators.

        Args:
            self (RBACManager): Instance of the RBACManager class.

        Returns:
            list[dict]: A list of dictionaries representing regulators.
        """
        try:
            result = self.user_db.execute_query(get_regulators_query)
            regulators = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in result]
            existing_regulator_count_result = self.user_db.execute_query(existing_regulator_count_query)
            existing_regulator_count = existing_regulator_count_result[0][0] if existing_regulator_count_result else 0
            limit_regulator_count = self.cfg["REGULATOR_LIMIT"]
            return regulators, existing_regulator_count, limit_regulator_count
        except Exception:
            return []
    
    def add_regulator(self: "RBACManager", regulator: str, description: str, LOB: str) -> dict:
        """Add a new regulator.

        Args:
            regulator (str): The name of the regulator.
            description (str): A description of the regulator.
            LOB (str): The line of business associated with the regulator.

        Returns:
            dict: The result of the database operation.
        """
        try:
            # Check for duplicate regulator
            check_params = {"regulator": regulator}
            duplicate_check = self.user_db.execute_query(check_duplicate_regulator_query, check_params)
            if duplicate_check:
                return {"error": "A regulator with the same Title already exists"}
                
            # Add new regulator
            add_params = {
                "regulator": regulator,
                "description": description.replace("'", "''"),  # Still handle special characters
                "LOB": LOB
            }
            result = self.user_db.execute_query(add_regulator_query, add_params)
            if result:  # Check if the result is valid
                return {"message": "Regulator added successfully"}
            else:
                return {"error": "Failed to add regulator"}
        except Exception:
            return {"error": "Exception occurred while adding regulator"}
    
    def edit_regulator(self: "RBACManager", regulator_id: str, regulator: str, description: str, LOB: str) -> dict:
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
            params = {
                "regulator_id": regulator_id,
                "regulator": regulator,
                "description": description,
                "LOB": LOB
            }
            result = self.user_db.execute_query(edit_regulator_query, params)
            return result
        except Exception:
            return {"error": "Failed to edit regulator"}

    def delete_regulator(self: "RBACManager", regulator_id: str) -> dict:
        """Delete a regulator.

        Args:
            regulator_id (str): The ID of the regulator to be deleted.

        Returns:
            dict: The result of the database operation.
        """
        try:
            # Get regulator name first
            name_params = {"regulator_id": regulator_id}
            regulator_name_result = self.user_db.execute_query(get_regulator_name_query, name_params)
            
            if regulator_name_result and isinstance(regulator_name_result, list) and len(regulator_name_result) > 0:
                regulator_name = regulator_name_result[0][0]  # Extract the first value
            else:
                return {"error": "Regulator not found"}
                
            # Delete the regulator
            delete_params = {"regulator_id": regulator_id}
            result = self.user_db.execute_query(delete_regulator_query, delete_params)
            
            # Update ACL rules to remove this regulator
            update_params = {"regulator_name": regulator_name}
            self.user_db.execute_query(update_acl_rule_query_in_regulator, update_params)
            
            return result
        except Exception:
            return {"error": "Failed to delete regulator"}
        
    def check_super_admin(self: "RBACManager") -> bool:
        """
        Check if the logged-in user is a super admin.

        Args:
            self (RBACManager): Instance of the RBACManager class.

        Returns:
            bool: True if the user is a super admin, False otherwise.
        """
        try:
            username = self.session.get("email", "UNKNOWN")

            # Validate the username
            if not username:
                logger.bind(phase="application").info("Username is empty, returning False")
                return False
                
            # Make sure self.user_db is properly initialized
            if not hasattr(self, 'user_db') or self.user_db is None:
                logger.bind(phase="application").info("Database connection not initialized")
                return False

            params = {"username": username}
            result = self.user_db.execute_query(super_admin_check_query, params)
            
            # Return True if result indicates super admin, False otherwise
            return bool(result and result[0][0] > 0)
            
        except Exception as e:
            logger.bind(phase="application").error(f"Error checking super admin status: {str(e)}")
            return False

    def get_super_admins(self: "RBACManager") -> list[dict]:
        """
        Retrieve all super admins.

        Args:
            self (RBACManager): Instance of the RBACManager class.

        Returns:
            list[dict]: A list of dictionaries representing super admins.
        """
        result = self.user_db.execute_query(get_super_admins_query)
        
        # Create a list of dictionaries from the result
        super_admins = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in result]
        
        return super_admins
    
    def add_super_admin(self: "RBACManager", username: str) -> dict:
        """
        Add a new super admin, if they are not already one.

        Args:
            self (RBACManager): Instance of the RBACManager class.
            username (str): The username of the new super admin.

        Returns:
            dict: A message indicating whether the user was added or already existed.
        """
        # Check if the user is already a Super Admin
        params = {"username": username}
        result = self.user_db.execute_query(super_admin_check_query, params)
        logger.bind(phase="application").info("result...", result)

        # Handle empty result safely
        if result and result[0][0] > 0:
            logger.bind(phase="application").info("User is already a Super Admin")
            return {"message": f"User '{username}' is already a Super Admin."}

        # Get user's LOB
        lob_params = {"username": username}
        lob_result = self.user_db.execute_query(lob_query, lob_params)        

        lob_value = lob_result[0][0] if lob_result and len(lob_result[0]) > 0 else None

        # Add the user as a Super Admin
        role = "Super Admin"
        regulator = "Full Access"
        add_result = self.add_acl_rule(username, role, regulator, lob_value)
        return {
            "message": f"User '{username}' has been successfully added as a Super Admin.", 
            "result": add_result
        }
    
    def edit_super_admin(self: "RBACManager", user_id: int, username: str) -> dict:
        """
        Edit an existing super admin.

        Args:
            self (RBACManager): Instance of the RBACManager class.
            user_id (int): The ID of the super admin to edit.
            username (str): The new username for the super admin.

        Returns:
            dict: The result of the database operation.
        """
        role = "Super Admin"
        regulator = "Full Access"
        result = self.edit_acl_rule(user_id, username, role, regulator)
        return result
    
    def delete_super_admin(self: "RBACManager", user_id: int) -> dict:
        """
        Delete a super admin.

        Args:
            self (RBACManager): Instance of the RBACManager class.
            user_id (int): The ID of the super admin to delete.

        Returns:
            dict: The result of the database operation.
        """
        result = self.delete_acl_rule(user_id)
        return result

    def permitted_regulators(self: "RBACManager") -> list[str]:
        """
        Get the list of permitted regulators for the logged-in user.

        Args:
            self (RBACManager): Instance of the RBACManager class.

        Returns:
            list[str]: The list of permitted regulators.
        """
        username = self.session.get("email", "UNKNOWN")
        # Validate the username
        if not username:
            logger.bind(phase="application").info("Username is empty")
            return False
        logger.bind(phase="application").info(f"Username: {username}")
        
        # Check if user is a super admin
        params = {"username": username}
        super_admin_result = self.user_db.execute_query(super_admin_check_query, params)
        logger.bind(phase="application").info(f"Super admin result: {super_admin_result}")
        
        if super_admin_result and super_admin_result[0][0] > 0:
            # Get all regulators for super admin
            all_regulators_query = "SELECT regulator FROM regulators;"
            result = self.user_db.execute_query(all_regulators_query)
            regulators = [row[0] for row in result]
        else:
            # Get specific regulators for non-super admin
            query_params = {"username": username}
            result = self.user_db.execute_query(permitted_regulators_query, query_params)
            formatted_regulators = [reg for sublist in result for reg in sublist]
            regulators = [reg for sublist in formatted_regulators for reg in sublist]
        
        public_regulators = self.cfg["PUBLIC_REGULATORS"]
        public_regulators_lower = [reg.lower() for reg in public_regulators ]
        filtered_regulators = [reg for reg in regulators if reg.lower() not in public_regulators_lower]
    
        return filtered_regulators
    
    def select_regulator_access(self: "RBACManager") -> dict:
        """
        Select regulator access for the logged-in user.

        Args:
            self (RBACManager): Instance of the RBACManager class.

        Returns:
            dict: A dictionary containing the user's regulators.
        """
        username = self.session.get("email", "UNKNOWN")
        # Validate the username
        if not username:
            logger.bind(phase="application").info("Username is empty")
            return False
        
        logger.bind(phase="application").info(f"Username: {username}")
        
        # Check if user is a super admin
        params = {"username": username}
        super_admin_result = self.user_db.execute_query(super_admin_check_query, params)
        logger.bind(phase="application").info(f"Super admin result: {super_admin_result}")
        
        # If the user is a super admin, fetch all regulators
        if super_admin_result and super_admin_result[0][0] > 0:
            all_regulators_query = "SELECT regulator FROM regulators;"
            result = self.user_db.execute_query(all_regulators_query)
            regulators = [row[0] for row in result]        
        # If the user is not a super admin, fetch specific regulators
        else:
            query_params = {"username": username}
            result = self.user_db.execute_query(select_regulator_access_query, query_params)
            # Flatten the result into a single list
            unique_regulators = set()
            
            # Flatten the nested lists and add to the set
            for row in result:
                # Handle the case where row[0] could be a single value or a list
                if isinstance(row[0], list):
                    for regulator in row[0]:
                        unique_regulators.add(regulator)
                else:
                    unique_regulators.add(row[0])
            
            # Convert back to a list
            regulators = list(unique_regulators)
                
        response_data = {"regulators": regulators}
        return response_data
 
    def check_access(self: "RBACManager", command: str) -> bool:
        """
        Check if the given username has access to the specified command for the given regulator.

        Args:
            command (str): The command to check access for.

        Returns:
            bool: True if the user has access, False otherwise.
        """
        try:
            username = self.session.get("email", "UNKNOWN")
            # Validate the username
            if not username:
                logger.bind(phase="application").info("Username is empty")
                return False
            logger.bind(phase="application").info(f"Username: {username}")       
            
            # Check if user is a super admin
            admin_params = {"username": username}
            super_admin_result = self.user_db.execute_query(super_admin_check_query, admin_params)
            logger.bind(phase="application").info(f"Super admin result: {super_admin_result}")
                        
            # Get regulator from the session and validate
            regulator = self.session.get("topics") or [self.cfg["PUBLIC_REGULATORS"][0].lower()]  # Default to first regulator in PUBLIC REGULATORS list
            if isinstance(regulator, list):
                regulator = regulator[0].lower() if regulator else self.cfg["PUBLIC_REGULATORS"][0].lower()
            else:
                regulator = regulator.lower()
            
            if self.cfg['WORKSPACE']:
                saas_workspace = f'{username}_workspace'
                regulator = saas_workspace
            # Check for webpage access
            webpages = self.cfg.get("WEBPAGES", [])   
            # Normalize command for comparison
            normalized_command = command.lower().replace("_", "-")
            normalized_webpages = [wp.lower() for wp in webpages]
            
            if normalized_command in normalized_webpages:         
                webpage_access = self.check_webpage_access(normalized_command, username)
                if webpage_access:
                    return True 
            
            # Check for command access
            if not regulator:
                logger.bind(phase="application").info("Regulator is not available.")
                return False
                
            if super_admin_result and super_admin_result[0][0] > 0:
                logger.bind(phase="application").info("Access granted: Super admin.")
                return True
    
            cmd_params = {
                "username": username,
                "regulator": regulator,
                "command": command
            }
            result = self.user_db.execute_query(access_command_query, cmd_params)
            logger.bind(phase="application").info("result...", result)
            
            # Check if result is not empty and process it
            if result and result[0][0]:
                logger.bind(phase="application").info("Access granted...")
                return True  # Access is granted
            
            logger.bind(phase="application").info(f"Access denied for user {username}: insufficient permissions.")
            return False
        except Exception:
            error_message = "Failed to check access"
            logger.bind(phase="application").error(error_message)
            logger.bind(phase="application").error("Traceback:", traceback.format_exc())
            return False
        
    def get_reader_access_regulators(self, username):
        """
        Get the regulators that the specified user has reader access to.
        
        Args:
            username (str): The username to check reader access for.
            
        Returns:
            list: The list of regulators the user has reader access to.
        """
        params = {"username": username}
        acl_regulator = self.user_db.execute_query(get_reader_access_regulators, params)
        result = [row._asdict() if hasattr(row, '_asdict') else dict(row) for row in acl_regulator]
        return result
    
    def check_webpage_access(self,command,username):
        logger.bind(phase="application").info(f"Command: {command}")
        
        # Escape username to prevent SQL injection
        safe_username = username.replace("'", "''")
        params = {
            "safe_username": safe_username,
            "command": command
        }
        result = self.user_db.execute_query(access_webpage_query, params)
        # Check if result is not empty and process it
        if result and result[0][0]:
            logger.bind(phase="application").info("Access granted...")
            return True
            
        logger.bind(phase="application").info("Access denied...")
        return False
    
    def check_audit_admin(self):
        username = self.session.get("email", "")
        # Validate the username
        if not username:
            logger.bind(phase="application").info("Username is empty")
            return False
        # Check if user is an audit admin
        params = {"username": username}
        result = self.user_db.execute_query(check_audit_admin_query, params)
        # Check if result is not empty and process it
        if result:
            return bool(result and result[0][0] > 0)
        
    def verify_acl_rule(self: "RBACManager", username: str, regulator:str | list[str]) -> bool:
        """Verify if an ACL rule exists for a given username and regulator.
        Args:
            username (str): The username to check.
            regulator (str): The regulator to check.
        Returns:
            bool: True if the ACL rule exists, False otherwise.
        """
        #write and format the query to check if the user has access to the regulator
        query_params = {"username": username, "regulator": regulator}
        result = self.user_db.execute_query(verify_acl_rule_query, query_params)
        return bool(result and result[0][0])
    
    def check_duplicate_regulator(self:"RBACManager", regulator: str) -> bool:
        """Check if a regulator already exists in the database.
        Args:
            regulator (str): The name of the regulator to check.
        Returns:
            bool: True if the regulator exists, False otherwise.
        """
        try:
            query_params = {"regulator": regulator}
            result = self.user_db.execute_query(check_duplicate_regulator_query, query_params)
            return bool(result)  # Return True if result is not empty
        except Exception:
            return False
        

    def get_token_limit(self: "RBACManager") -> dict:
        try:
            limit_result = self.text_db.execute_query(get_token_limit_query)
            token_usage_result = self.text_db.execute_query(get_total_output_tokens_query)

            if limit_result:
                row = limit_result[0]
                output_tokens = token_usage_result[0].get("total_output_tokens", 0) if token_usage_result else 0

                return {
                    "token_limit": row.get("token_limit"),
                    "max_token_value": row.get("max_token_value"),
                    "output_tokens_used": output_tokens
                }
        except Exception as e:
            logger.bind(phase="application").error("Error fetching token limit:", e)

        return {"error": "Could not fetch token limit"}, 500


    def change_token_limit(self: "RBACManager", increment_by: int) -> dict:
        try:
            # 1. Fetch current max_token_value using execute_query (read operation)
            result = self.text_db.execute_query("SELECT max_token_value FROM token_limit_config LIMIT 1;")
            if not result:
                return {"success": False, "message": "No configuration found."}

            current_max = result[0].get("max_token_value", 0)
            new_max = current_max + increment_by

            # 2. Manually use SQLAlchemy Session to perform the update (write operation)
            with Session(self.text_db.engine) as session:
                update_stmt = text("UPDATE token_limit_config SET max_token_value = :new_max")
                session.execute(update_stmt, {"new_max": new_max})
                session.commit()

            return {"success": True, "message": "Token limit incremented successfully"}
        
        except Exception as e:
            logger.bind(phase="application").info("Error incrementing token limit:", e)
            return {"success": False, "message": "Failed to update token limit"}

    
    def check_billing_admin(self):
        username = self.session.get("email", "")
        query = check_billing_admin_query.format(username=username)
        result = self.user_db.execute_query(query)
        if result:
            return bool(result and result[0][0] > 0)
    
    def get_user_token_usage(self, api: bool = False) -> None:
        """Get the token usage for a user.

        If your CONFIG key TOKEN_USAGE_METRIC is set to 'input', 'output', or 'total',
        this will return just that single number.  Otherwise it returns a dict
        with all three metrics."""

        user_name = self.session.get('email')
        logger.bind(phase="application").info(f"User name: {user_name}")

        # 1) Fetch all three at once:
        query = f"""
        SELECT
        COALESCE(SUM(input),  0) AS input_tokens,
        COALESCE(SUM(output), 0) AS output_tokens,
        COALESCE(SUM(input + output), 0) AS total_tokens
        FROM doctoken
        WHERE user_name = '{user_name}'
        """
        result = self.text_db.execute_query(query)
        if not result:
            # no rows → zero everything
            metrics = {"input":  0, "output": 0, "total": 0}
        else:
            row = result[0]
            metrics = {
                "input":  row["input_tokens"],
                "output": row["output_tokens"],
                "total":  row["total_tokens"],
            }

        # 2) If caller just wants one metric, read it from your config:
        metric_name = self.cfg.get("TOKEN_USAGE_METRIC", "").lower()
        if metric_name in metrics:
            # return a single int
            return metrics[metric_name]

        # 3) Otherwise give them everything
        return metrics

    
    def get_user_token_limit_and_state(self,api: bool = False) -> tuple[int | None, str | None]:
        """Get user token limit and state from user_token_quota table.

        Parameterss
        ----------
        user_name : str
            The username for which token limit and state are retrieved.

        Returns
        -------
        tuple
            A tuple containing the token limit and state of the user.

        """
        user_name = self.session.get('email')
        query = """
        SELECT token_limit, state FROM user_token_quota WHERE user_name = '{user_name}'
        """
        result = self.text_db.execute_query(query.format(user_name=user_name))
        if not result:
            return None, None
        return result[0]['token_limit'], result[0]['state']
    
    def get_global_token_limit(self) -> int | None:
        """Get global token limit from token_limit_config table.

        Returns
        -------
        int | None
            The global token limit.

        """
        query = """
        SELECT max_token_value FROM token_limit_config LIMIT 1
        """
        result = self.text_db.execute_query(query)
        logger.bind(phase="application").info(f"Global token limit result: {result}")
        return result[0]['max_token_value'] if result else None


    def get_global_token_usage(self):
        """Get the global token usage across all users.

        If your CONFIG key TOKEN_USAGE_METRIC is set to 'input', 'output', or 'total',
        this will return just that single number.  Otherwise it returns a dict
        with all three metrics."""
        
        # 1) Fetch all three metrics at once:
        query = """
        SELECT
        COALESCE(SUM(input),  0) AS input_tokens,
        COALESCE(SUM(output), 0) AS output_tokens,
        COALESCE(SUM(input + output), 0) AS total_tokens
        FROM doctoken
        """
        result = self.text_db.execute_query(query)
        if not result:
            # no rows → zero everything
            metrics = {"input":  0, "output": 0, "total": 0}
        else:
            row = result[0]
            metrics = {
                "input":  row["input_tokens"],
                "output": row["output_tokens"],
                "total":  row["total_tokens"],
            }

        # 2) If caller just wants one metric, read it from your config:
        metric_name = self.cfg.get("TOKEN_USAGE_METRIC").lower()
        if metric_name in metrics:
            # return a single int
            return metrics[metric_name]

        # 3) Otherwise give them everything
        return metrics
    
        
    def get_total_token_usage(self) -> int:
        """Get the total token usage across all users.

        Returns
        -------
        int
            The total token usage across all users.
        """
        query = """
        SELECT COALESCE(SUM(input + output), 0) AS tokens_used 
        FROM doctoken
        """
        result = self.text_db.execute_query(query)
        return result[0]['tokens_used'] if result else 0


    def get_all_users_data(self) -> list[dict]:
        """Get complete token quota and usage data for all users.

        Returns
        -------
        list
            A list of dictionaries containing user_name, token_limit, state, 
            and tokens_used (based on TOKEN_USAGE_METRIC) for each user.
        """
        # First, get all users' quota information
        quota_query = """
        SELECT user_name, token_limit, state 
        FROM user_token_quota
        """
        quota_result = self.text_db.execute_query(quota_query)
        
        users_data = []
        metric_name = self.cfg.get("TOKEN_USAGE_METRIC", "total").lower()
        
        # Debug print to verify the metric name
        print(f"Using TOKEN_USAGE_METRIC: {metric_name}")
        
        for user_data in quota_result:
            user_name = user_data['user_name']
            
            # Use parameterized query with dictionary parameter
            usage_query = """
            SELECT COALESCE(SUM(input), 0) AS input_tokens,
                COALESCE(SUM(output), 0) AS output_tokens,
                COALESCE(SUM(input + output), 0) AS total_tokens
            FROM doctoken 
            WHERE user_name = :user_name
            """
            
            # Execute query with dictionary parameter (this is the fix)
            usage_result = self.text_db.execute_query(usage_query, {"user_name": user_name})
            
            if not usage_result:
                metrics = {"input": 0, "output": 0, "total": 0}
            else:
                row = usage_result[0]
                metrics = {
                    "input": row["input_tokens"],
                    "output": row["output_tokens"],
                    "total": row["total_tokens"],
                }
            
            # Debug print to verify metrics
            print(f"User {user_name} metrics: {metrics}")
            
            # Select the required metric based on TOKEN_USAGE_METRIC
            if metric_name == "input":
                tokens_used = metrics["input"]
            elif metric_name == "output":
                tokens_used = metrics["output"]
            else:  # default to total
                tokens_used = metrics["total"]
            
            # Debug print to verify selected value
            print(f"User {user_name} selected tokens_used ({metric_name}): {tokens_used}")
            
            users_data.append({
                "user_name": user_data["user_name"],
                "token_limit": user_data["token_limit"],
                "state": user_data["state"],
                "tokens_used": tokens_used
            })
        
        return users_data
    
    def update_user_token_state(self: "RBACManager", user_name: str, state: str) -> dict:
        """Update the token state for a user.

        Parameters
        ----------
        user_name : str
            The username for which the token state is updated.
        state : str
            The new state to set for the user.

        Returns
        -------
        dict
            A dictionary indicating success or failure of the operation.
        """
        try:
            result = self.text_db.update_user_token_state(user_name, state)
            return result
        except Exception as e:
            logger.bind(phase="application").error(f"Error updating token state: {str(e)}",)
            return {"error": f"Exception occurred while updating token state: {str(e)}"}
    
    def edit_user_token(self: "RBACManager", user_name: str, token_limit: int) -> dict:
        """Edit the token limit for a user.

        Parameters
        ----------
        user_name : str
            The username for which the token limit is updated.
        token_limit : int
            The new token limit to set for the user.

        Returns
        -------
        dict
            A dictionary indicating success or failure of the operation.
        """
        try:
            result = self.text_db.edit_user_token_limit(user_name, token_limit)
            logger.bind(phase="application").info("result...", result) 
            return result
        except Exception as e:
            logger.bind(phase="application").error(f"Error updating token limit: {str(e)}")
            return {"error": "Exception occurred while updating token limit."}
        
    def delete_user_tokens(self: "RBACManager", user_name: str) -> dict:
        """Delete all tokens for a user.

        Parameters
        ----------
        user_name : str
            The username for which the tokens are deleted.

        Returns
        -------
        dict
            A dictionary indicating success or failure of the operation.
        """
        try:
            delete_user_tokens_query = """
            DELETE FROM doctoken
            WHERE user_name = :user_name
            """
            params = {"user_name": user_name}
            result = self.text_db.execute_query(delete_user_tokens_query, params)
            logger.bind(phase="application").info("result...", result)
            if result:
                return {"message": f"All tokens for user '{user_name}' have been deleted."}
            else:
                return {"error": "Failed to delete tokens."}
        except Exception as e:
            logger.bind(phase="application").error(f"Error deleting tokens: {str(e)}")
            return {"error": "Exception occurred while deleting tokens."}
    
    @trace
    def create_entry_for_token(self, email, token):
        """Create a new entry for a token."""
        try:
            token = int(token)
            org_token = self.get_token_limit()

            max_token_value = org_token.get("max_token_value", 0)
            used_token = self.get_global_token_usage()

            if token < max_token_value and (used_token + token) <= max_token_value:
                entry = self.text_db.create_token_entry(email, token)
                if entry:
                    return {"success": True}
                else:
                    return {"error": "Failed to create token entry."}  
            else:
                return {"error": "Token limit exceeded."}

        except Exception as e:
            logger.bind(phase="application").error("Error occurred while creating token entry:", e)
            return {"error": str(e)}  # ✅ always return dict

    
    def delete_user_token_quota(self, username):
        result = self.text_db.delete_user_token_quota(username)
        return result