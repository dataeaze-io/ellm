from dynaconf import Dynaconf
from flask import request, jsonify
from backend.non_functional_block.rbac.rbac_handler import RBACManager


class RbacManagerWrapper:
    """
    A Flask wrapper for managing RBAC (Role-Based Access Control) operations.
    
    Attributes:
        app (Flask): The Flask app instance.
        session (dict): The session information for the current user.
        cfg (Dynaconf): Configuration object containing RBAC rules, roles, and other settings.
        rbac_handler (RBACManager): Handles the core RBAC logic, such as adding roles, ACL rules, etc.
    """
    def __init__(self, app, session: dict, cfg:Dynaconf,user_db: str, text_db: str):
        """
        Initializes the RBACManagerWrapper with a Flask app, session, and configuration.
        Registers all RBAC routes on the provided Flask app.

        Args:
            app (Flask): The Flask app where the routes will be registered.
            session (dict): A dictionary containing session information.
            cfg (Dynaconf): A configuration object containing RBAC rules and settings.
        """
        self.app = app
        self.session = session
        self.cfg = cfg
        self.user_db=user_db
        self.text_db=text_db
        self.rbac_handler = RBACManager(session=session, user_db=self.user_db,cfg=self.cfg, text_db=self.text_db)
        self.app.before_request(self.set_super_admin_status)
        self.register_routes()

    def register_routes(self:"RbacManagerWrapper"):
        """
        Registers the RBAC-related routes with the Flask app.
        Each route is associated with an RBAC management action, such as adding roles, ACL rules, etc.
        """
        self.app.route("/rbac/add_acl_rule", methods=["POST"])(self.add_acl_rule)
        self.app.route('/rbac/get_acl_rules', methods=['GET'])(self.get_acl_rules)
        self.app.route('/rbac/delete_acl_rule', methods=['POST'])(self.delete_acl_rule)
        self.app.route('/rbac/edit_acl_rule', methods=['POST'])(self.edit_acl_rule)
        self.app.route('/rbac/add_role', methods=['POST'])(self.add_role)
        self.app.route('/rbac/get_roles', methods=['GET'])(self.get_roles)
        self.app.route('/rbac/delete_role', methods=['POST'])(self.delete_role)
        self.app.route('/rbac/edit_role', methods=['POST'])(self.edit_role)
        
        self.app.route('/rbac/get_regulators', methods=['GET'])(self.get_regulators)
        self.app.route('/rbac/add_regulator', methods=['POST'])(self.add_regulator)
        self.app.route('/rbac/edit_regulator', methods=['POST'])(self.edit_regulator)
        self.app.route('/rbac/delete_regulator', methods=['POST'])(self.delete_regulator)
        
        self.app.route('/rbac/is_super_admin', methods=['GET'])(self.is_super_admin)
        self.app.route('/rbac/get_super_admins', methods=['GET'])(self.get_super_admins)
        self.app.route('/rbac/add_super_admin', methods=['POST'])(self.add_super_admin)
        self.app.route('/rbac/edit_super_admin', methods=['POST'])(self.edit_super_admin)
        self.app.route("/rbac/delete_super_admin", methods=['POST'])(self.delete_super_admin)
        self.app.route("/rbac/get_operations", methods=['GET'])(self.get_operations)
        self.app.route("/rbac/get_lobs", methods=['GET'])(self.get_lobs)
        self.app.route("/rbac/get_public_regulator", methods=['GET'])(self.get_public_regulators)
        self.app.route("/rbac/permitted_regulators",methods=['GET'])(self.permitted_regulators)
        self.app.route("/rbac/select_regulator_access",methods=['GET'])(self.select_regulator_access)
        self.app.route("/get_username",methods=['GET'])(self.get_user_firstname)
        self.app.route("/rbac/is_audit_admin",methods=['GET'])(self.is_audit_admin)
        self.app.route("/rbac/is_billing_admin",methods=['GET'])(self.is_billing_admin)
        
        self.app.route("/rbac/get_token_limit",methods=['GET'])(self.get_token_limit)
        self.app.route("/rbac/change_token_limit",methods=['POST'])(self.change_token_limit)
        self.app.route("/rbac/token_quota",methods=['GET'])(self.token_quota)
        self.app.route("/rbac/update_user_token_state",methods=['POST'])(self.update_user_token_state)
        self.app.route("/rbac/edit_user_token_usage",methods=['POST'])(self.edit_user_token)
        self.app.route("/rbac/delete_user_token_usage", methods=['POST'])(self.delete_user_tokens)
    
    def get_token_limit(self: "RbacManagerWrapper"):
        result = self.rbac_handler.get_token_limit()
        print("RRRRRRRREESSSSSSSSSS: ", result, flush=True)
        if result:
            return jsonify(result)
        return jsonify({"error": "Could not fetch token limit"}), 500
    
    def change_token_limit(self: "RbacManagerWrapper"):
        data = request.get_json()
        increment_by = data.get("increment_by")
        if increment_by is None or not isinstance(increment_by, int):
            return jsonify({"success": False, "message": "Invalid increment value"}), 400

        result = self.rbac_handler.change_token_limit(increment_by)
        return jsonify(result)

    
    def get_user_firstname(self:"RbacManagerWrapper"):
        """
        API endpoint handler that retrieves the user's first and last name.

        This method calls the `get_user_firstname` method from the RBAC manager.
        If the user is found, it returns a JSON response containing the user's names.
        If the user is not found, it returns a 404 error with a message.

        Returns:
            Response: A Flask JSON response containing user names or an error message.
        """
        result = self.rbac_handler.get_user_firstname()
        if result is not None:
            return jsonify(result)
        return jsonify({"error": "User name not found"}), 404
        
    def get_public_regulators(self:"RbacManagerWrapper"):
        """
        Returns the list of public regulators from the configuration.

        Returns:
            Response: A JSON response containing the list of public regulators or a 404 error if not found.
        """
        public_regulators = self.cfg["PUBLIC_REGULATORS"]
        username = self.session.get("email")
        reader_access_regulators = [row['regulator'] for row in self.rbac_handler.get_reader_access_regulators(username) or []]
        reader_access_regulators = [item for sublist in reader_access_regulators for item in sublist] 
        if public_regulators:
            combined_regulators = list(set(public_regulators + reader_access_regulators))
            return jsonify(combined_regulators)

    def get_operations(self:"RbacManagerWrapper"):
        """
        Returns the list of operations defined in the configuration.

        Returns:
            Response: A JSON response containing the list of operations.
        """
        operations = self.cfg["OPERATIONS_LIST"]
        if operations:
            return jsonify(operations)
        
    def get_lobs(self:"RbacManagerWrapper"):
        """
        Returns the list of Lines of Business (LOBs) defined in the configuration.

        Returns:
            Response: A JSON response containing the list of LOBs.
        """
        lobs = self.cfg["LOBS_LIST"]
        if lobs:
            return jsonify(lobs)
    
    def add_acl_rule(self: "RbacManagerWrapper"):
        """
        Adds a new ACL rule to the system.
        Expects a JSON payload containing the 'username', 'role', and 'regulators'.

        Returns:
            Response: 
                - 201: If the ACL rule is added successfully.
                - 400: If any required field is missing from the input.
                - 500: If there was a failure in adding the ACL rule.
        """
        data = request.get_json()
        # Extract required fields from the input
        username = data.get("username")
        role = data.get("role")
        regulator = data.get("regulators")  # Ensure the key is consistent with your data

        # Validate that all required parameters are provided
        if not username:
            return jsonify({"message": "Username is required"}), 400
        if not role:
            return jsonify({"message": "Role is required"}), 400
        if not regulator:
            return jsonify({"message": "Regulator is required"}), 400

        # Proceed to add ACL rule if all required parameters are valid
        result = self.rbac_handler.add_acl_rule(username, role, regulator)
        # Check the result for a specific message
        if isinstance(result, dict) and "message" in result:
            return jsonify(result), 200  # If there's a message indicating full access
        elif result:
            return jsonify({"message": "ACL rule added successfully"}), 201
        else:
            return jsonify({"message": "Failed to add ACL rule"}), 500


    def get_acl_rules(self:"RbacManagerWrapper"):
        """
        Retrieve all ACL rules.

        Returns:
            A JSON response containing the ACL rules and a 200 status code.
        """
        result = self.rbac_handler.get_acl_rules()
        return jsonify(result), 200

    def delete_acl_rule(self:"RbacManagerWrapper"):
        """
        Delete an ACL rule by its ID.

        Request JSON should contain:
            - acl_id (str): The ID of the ACL rule to delete.

        Returns:
            A JSON response indicating success or failure of the deletion and a 200 status code.
        """
        data = request.get_json()
        acl_id = data.get("acl_id")
        result = self.rbac_handler.delete_acl_rule(acl_id)
        if result:
            return jsonify({"message": "ACL rule deleted successfully"}), 200
        else:
            return jsonify({"message": "Failed to delete ACL rule "}), 200
    

    def edit_acl_rule(self:"RbacManagerWrapper"):
        """
        Edit an existing ACL rule.

        Request JSON should contain:
            - username (str): The username associated with the ACL rule.
            - acl_id (str): The ID of the ACL rule to edit.
            - role (str): The new role for the ACL rule.
            - regulators (list): List of regulators associated with the ACL rule.

        Returns:
            A JSON response indicating success or failure of the update and a corresponding status code.
        """
        data = request.get_json()
        username = data.get("username")
        acl_id = data.get("acl_id")
        role = data.get("role")
        regulator = data.get("regulators")

        # Ensure all required fields are provided
        if not acl_id or not username or not role:
            return jsonify({"message": "ACL ID, Username, and Role are required"}), 400

        # Call the handler to edit the ACL rule
        result = self.rbac_handler.edit_acl_rule(acl_id, username, role, regulator)

        if result:
            return jsonify({"message": "ACL rule updated successfully"}), 200
        else:
            return jsonify({"message": "Failed to update ACL rule"}), 500


    def get_roles(self:"RbacManagerWrapper"):
        """
        Retrieve all roles.

        Returns:
            A JSON response containing the roles and a 200 status code.
        """
        result = self.rbac_handler.get_roles()
        return jsonify(result), 200

    def add_role(self:"RbacManagerWrapper"):
        """
        Add a new role.

        Request JSON should contain:
            - role (str): The name of the role.
            - operations (list): List of operations associated with the role.
            - description (str): Description of the role.

        Returns:
            A JSON response indicating success or failure of the addition and a corresponding status code.
        """
        data = request.get_json()

        role = data.get("role")
        if not role:
            return jsonify({"error": "Role is required"}), 400
        operation = data.get("operations")
        if not operation:
            return jsonify({"error": "Operations is required"}), 400
        
        description = data.get("description")
        if not description:
            return jsonify({"error": "description is required"}), 400

        try:
            result = self.rbac_handler.add_role(role, operation,description)

            if result:
                return jsonify({"message": "Role added successfully"}), 201
        except Exception:
            return jsonify({"error": "Failed to add role"}), 500

    def delete_role(self:"RbacManagerWrapper"):
        """
        Delete a role by its ID.

        Request JSON should contain:
            - role_id (str): The ID of the role to delete.

        Returns:
            A JSON response indicating success or failure of the deletion and a 200 status code.
        """
        data = request.get_json()
        role_id = data.get("role_id")
        result = self.rbac_handler.delete_role(role_id)
        if result:
            return jsonify({"message": "Role deleted successfully"}), 200
        else:
            return jsonify({"message": "Failed to delete Role"}), 200

    def edit_role(self:"RbacManagerWrapper"):
        """
        Edit an existing role.

        Request JSON should contain:
            - role_id (str): The ID of the role to edit.
            - role (str): The new name for the role.
            - description (str): New description for the role.
            - operations (list): List of new operations associated with the role.

        Returns:
            A JSON response indicating success or failure of the update and a corresponding status code.
        """
        data = request.get_json()
        role_id = data.get("role_id")
        role = data.get("role")
        description = data.get("description")
        operations = data.get("operations")

        # Validate required fields
        if not all([role_id, role, description, operations]):
            return jsonify({"error": "Missing required fields"}), 400

        result = self.rbac_handler.edit_role(role_id, role, description, operations)
        if result:
            return jsonify({"message": "Role updated successfully"}), 200
        else:
            return jsonify({"message": "Failed to update Role"}), 200
    
    def get_regulators(self: "RbacManagerWrapper"):
        """
        Retrieve all regulators.

        Returns:
            A JSON response containing the regulators, existing regulator count, 
            regulator limit, and a 200 status code.
        """
        try:
            regulators, existing_regulator_count, limit_regulator_count = self.rbac_handler.get_regulators()
            response = {
                "regulators": regulators,
                "existing_regulator_count": existing_regulator_count,
                "regulator_limit": limit_regulator_count
            }
            return jsonify(response), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    def add_regulator(self:"RbacManagerWrapper"):
        """
        Add a new regulator.

        Request JSON should contain:
            - regulator (str): The name of the regulator.
            - description (str): Description of the regulator.
            - LOB (str): Line of business associated with the regulator.

        Returns:
            A JSON response indicating success or failure of the addition and a corresponding status code.
        """
        data = request.get_json()
        regulator = data.get("regulator")
        description = data.get("description")
        LOB = data.get("LOB")
        if not all([regulator, description, LOB]):
            return jsonify({"error": "Missing required fields"}), 400
        try:
            result = self.rbac_handler.add_regulator(regulator, description, LOB)
            if "error" in result:
                return jsonify({"error": result["error"]}), 409   # Return the error if insertion failed
            return jsonify(result), 201  # Return success message if added
        except Exception:
            return jsonify({"error": "Failed to add regulator"}), 500
        
    def edit_regulator(self:"RbacManagerWrapper") -> tuple[dict, int]:
        """
        Edit an existing regulator.

        Request JSON should contain:
            - regulator_id (str): The ID of the regulator to edit.
            - regulator (str): The new name for the regulator.
            - description (str): New description for the regulator.
            - LOB (str): New line of business associated with the regulator.

        Returns:
            A JSON response indicating success or failure of the update and a corresponding status code.
        """
        try:
            data = request.get_json()
            regulator_id = data.get("regulator_id")
            regulator = data.get("regulator")
            description = data.get("description")
            LOB = data.get("LOB")
            result = self.rbac_handler.edit_regulator(regulator_id,regulator, description, LOB)
            if result:
                return jsonify({"message": "Role updated successfully"}), 201
            else:
                return jsonify({"error": "Failed to updtae role"}), 500
        except Exception:
            return jsonify({"error": "Failed to update role"}), 500
            
    
    def delete_regulator(self:"RbacManagerWrapper") -> tuple[dict, int]:
        """
        Deletes a regulator.

        Returns:
            tuple: A JSON response with a message and the HTTP status code.
        """
        try:
            data = request.get_json()
            regulator_id = data.get("regulator_id")
            if not regulator_id:
                return jsonify({"error": "Regulator ID is required"}), 400

            result = self.rbac_handler.delete_regulator(regulator_id)
            if result:
                return jsonify({"message": "Regulator deleted successfully"}), 200
            else:
                return jsonify({"error": "Failed to delete regulator"}), 500
        except Exception:
            return jsonify({"error": "Failed to delete regulator"}), 500
    
    def is_super_admin(self:"RbacManagerWrapper"):
        """
        Checks if the current user is a super admin.

        Returns:
            tuple: A JSON response with a message indicating whether the user is 
                a super admin and the HTTP status code.
        """
        super_admin_result = self.rbac_handler.check_super_admin()
        
        # Access the count value correctly from the tuple
        if super_admin_result:
            return jsonify({'message': 'User is a super admin', 'is_super_admin': True}), 200
        else:
            return jsonify({'message': 'User is not a super admin', 'is_super_admin': False}), 200

        
    def get_super_admins(self:"RbacManagerWrapper"):
        """
        Retrieves the list of unique super admins.

        Returns:
            tuple: A JSON response containing a list of unique super admins
                and the HTTP status code.
        """
        super_admin_result = self.rbac_handler.get_super_admins()
        # Use a set to track seen usernames
        seen_usernames = set()
        unique_super_admins = []

        for item in super_admin_result:
            username = item['username']
            # Check if the username is already seen
            if username not in seen_usernames:
                seen_usernames.add(username)
                unique_super_admins.append(item)  # Append the entire item (including acl_id)

        return jsonify(unique_super_admins), 200
    
    def add_super_admin(self: "RbacManagerWrapper"):
        """
        Endpoint to add a new Super Admin.

        This function reads the request data to get the email ID and
        calls the underlying RBAC handler's add_super_admin method.

        Returns:
            A success message if the Super Admin is added, or an appropriate
            error message if the operation fails.
        """
        try:
            # Get data from the request
            data = request.get_json()
            print("data...", data, flush=True)
            
            username = data.get("email_id")
            if not username:
                return jsonify({"message": "Email ID is required"}), 400
            
            # Call the RBAC handler to add the Super Admin
            result = self.rbac_handler.add_super_admin(username)

            # Check result and provide a response based on the outcome
            if result and result.get("message"):
                return jsonify({"message": result["message"]}), 200
            else:
                return jsonify({"message": "Failed to add Super Admin"}), 500
        
        except Exception:
            print("Error while adding Super Admin", flush=True)
            return jsonify({"message": "Internal Server Error"}), 500

            

    def edit_super_admin(self:"RbacManagerWrapper"):
        """
        Edits the details of an existing Super Admin.

        Returns:
            tuple: A JSON response with a message indicating success or failure
                and the HTTP status code.
        """
        data = request.get_json()
        user_id = data.get("user_id")
        username = data.get("email_id")
        result = self.rbac_handler.edit_super_admin(user_id,username)
        if result:
            return jsonify({"message": "super admin edited successfully"}), 200
        else:
            return jsonify({"message": "Failed to edit super admin"}), 200
    
    def delete_super_admin(self:"RbacManagerWrapper"):
        """
        Deletes a Super Admin based on the provided user ID.

        Returns:
            tuple: A JSON response with a message indicating success or failure
                and the HTTP status code.
        """
        data = request.get_json()
        user_id = data.get("user_id")
        result = self.rbac_handler.delete_super_admin(user_id)
        if result:
            return jsonify({"message": "super admin deleted successfully"}), 200
        else:
            return jsonify({"message": "Failed to delete super admin"}), 200
    
    def permitted_regulators(self:"RbacManagerWrapper"):
        """
        Retrieves the regulators that the current user is permitted to access.

        Returns:
            tuple: A JSON response containing a list of permitted regulators
                and the HTTP status code.
        """
        result = self.rbac_handler.permitted_regulators()
        if result is None:
            return jsonify({"regulators": []}), 200
      
        return jsonify({"regulators": result}), 200
    
    def select_regulator_access(self:"RbacManagerWrapper"):
        """
        Selects and retrieves the regulators that the current user has access to.

        Returns:
            tuple: A JSON response containing the list of regulators
                and the HTTP status code.
        """
        result = self.rbac_handler.select_regulator_access()
        
        if result is None:
            return jsonify({"regulators": []}), 200
        
        # Returning the flat list of regulators
        return jsonify(result), 200
    
    def set_super_admin_status(self:"RbacManagerWrapper"):
        """
        Checks if the user is a super admin and updates the session accordingly.
        """
        try:
            super_admin_result = self.rbac_handler.check_super_admin()
            self.session['is_super_admin'] = super_admin_result

        except Exception:
            print("Error while setting super admin status", flush=True)
            self.session['is_super_admin'] = False
    
    def is_audit_admin(self:"RbacManagerWrapper"):
        """
        Checks if the current user is a super admin.

        Returns:
            tuple: A JSON response with a message indicating whether the user is 
                a super admin and the HTTP status code.
        """
        audit_admin_result = self.rbac_handler.check_audit_admin()
        
        # Access the count value correctly from the tuple
        if audit_admin_result:
            return jsonify({'message': 'User is a audit admin', 'is_audit_admin': True}), 200
        else:
            return jsonify({'message': 'User is not a audit admin', 'is_audit_admin': False}), 200

    def is_billing_admin(self):
        """
        Checks if the current user is a billing admin.

        Returns:
            tuple: A JSON response with a message indicating whether the user is 
                a super admin and the HTTP status code.
        """
        billing_admin_result = self.rbac_handler.check_billing_admin()
        
        # Access the count value correctly from the tuple
        if billing_admin_result:
            return jsonify({'message': 'User is a billing admin', 'is_billing_admin': True}), 200
        else:
            return jsonify({'message': 'User is not a billing admin', 'is_billing_admin': False}), 200
        
    
    def token_quota(self:"RbacManagerWrapper"):
        """
        Retrieves the token limit for the current user.

        Returns:
            tuple: A JSON response containing the token limit and the HTTP status code.
        """
        total_token_used = self.rbac_handler.get_total_token_usage()
    
        # Get all users' quotas and usage information
        users_data = self.rbac_handler.get_all_users_data()
        
        return jsonify({
            'total_tokens_used': total_token_used,
            'users': users_data
        }), 200
    
    def update_user_token_state(self:"RbacManagerWrapper"):
        """
        Updates the token state for a user.

        Returns:
            tuple: A JSON response indicating success or failure of the update and a corresponding status code.
        """
        data = request.get_json()
        print("DATA: ", data, flush=True)
        user_id = data.get("user_name")
        token_state = data.get("state")
        
        if not user_id or not token_state:
            return jsonify({"success": False,
                        "error": "user_name and valid state are required"}), 400
        result = self.rbac_handler.update_user_token_state(user_id, token_state)
        
        if "error" in result:
            return jsonify({"success": False, "error": result["error"]}), 500
        if "warning" in result:
            return jsonify({"success": True, "warning": result["warning"]}), 200
            
        return jsonify({"success": True,
                    "message": "Token state updated successfully"}), 200
    
    def edit_user_token(self:"RbacManagerWrapper"):
        """
        Edits the token for a user.

        Returns:
            tuple: A JSON response indicating success or failure of the update and a corresponding status code.
        """
        data = request.get_json()
        print("DATA: ", data, flush=True)
        user_id = data.get("user_name")
        token = data.get("token")
        
        if not user_id or not token:
            return jsonify({"error": "User ID and token are required"}), 400
        
        result = self.rbac_handler.edit_user_token(user_id, token)
        print("RESULT: ", result, flush=True)
        if result:
            return jsonify({"success": True,
                    "message": "Token state updated successfully"}), 200
    
    def delete_user_tokens(self:"RbacManagerWrapper"):
        """
        Deletes the tokens for a user.

        Returns:
            tuple: A JSON response indicating success or failure of the deletion and a corresponding status code.
        """
        data = request.get_json()
        user_id = data.get("user_name")
        
        if not user_id:
            return jsonify({"error": "User ID is required"}), 400
        
        result = self.rbac_handler.delete_user_tokens(user_id)
        
        if result:
            return jsonify({"message": "Tokens deleted successfully"}), 200
        else:
            return jsonify({"error": "Failed to delete tokens"}), 500