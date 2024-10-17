from dynaconf import Dynaconf
from flask import request, jsonify
from backend.non_functional_block.rbac.rbac_handler import RBACManager


class RbacManagerWrapper:
    def __init__(self, app, session: dict, cfg: Dynaconf):
        self.app = app
        self.session = session
        self.cfg = cfg
        self.rbac_handler = RBACManager(session=session, cfg=cfg)
        self.register_routes()

    def register_routes(self:"RbacManagerWrapper"):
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
        self.app.route("/rbac/permitted_regulators",methods=['GET'])(self.permitted_regulators)
        self.app.route("/rbac/select_regulator_access",methods=['GET'])(self.select_regulator_access)

    def get_operations(self:"RbacManagerWrapper"):
        result = self.rbac_handler.get_operations()
        if result:
            return jsonify(result)
        
    def get_lobs(self:"RbacManagerWrapper"):
        result = self.rbac_handler.get_lobs()
        if result:
            return jsonify(result)
    
    def add_acl_rule(self: "RbacManagerWrapper"):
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
        result = self.rbac_handler.get_acl_rules()
        return jsonify(result), 200

    def delete_acl_rule(self:"RbacManagerWrapper"):
        data = request.get_json()
        acl_id = data.get("acl_id")
        result = self.rbac_handler.delete_acl_rule(acl_id)
        if result:
            return jsonify({"message": "ACL rule deleted successfully"}), 200
        else:
            return jsonify({"message": "Failed to delete ACL rule "}), 200
    

    def edit_acl_rule(self:"RbacManagerWrapper"):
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
        result = self.rbac_handler.get_roles()
        return jsonify(result), 200

    def add_role(self:"RbacManagerWrapper"):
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
            else:
                return jsonify({"error": "Failed to add role"}), 500
        except Exception:
            return jsonify({"error": "Failed to add role"}), 500

    def delete_role(self:"RbacManagerWrapper"):
        data = request.get_json()
        role_id = data.get("role_id")
        result = self.rbac_handler.delete_role(role_id)
        if result:
            return jsonify({"message": "Role deleted successfully"}), 200
        else:
            return jsonify({"message": "Failed to delete Role"}), 200

    def edit_role(self:"RbacManagerWrapper"):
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
    
    def get_regulators(self:"RbacManagerWrapper"):
        result = self.rbac_handler.get_regulators()
        return jsonify(result), 200
    
    def add_regulator(self:"RbacManagerWrapper"):
        data = request.get_json()
        regulator = data.get("regulator")
        description = data.get("description")
        LOB = data.get("LOB")
        if not all([regulator, description, LOB]):
            return jsonify({"error": "Missing required fields"}), 400
        try:
            result = self.rbac_handler.add_regulator(regulator, description, LOB)
            if "error" in result:
                return jsonify(result), 500  # Return the error if insertion failed
            else:
                return jsonify(result), 201  # Return success message if added
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    def edit_regulator(self:"RbacManagerWrapper") -> tuple[dict, int]:
        """
        Edits an existing regulator.

        Returns:
            tuple: A JSON response with a message and the HTTP status code.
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
        except Exception as e:
            return jsonify({"error": str(e)}), 500
            
    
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
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    def is_super_admin(self:"RbacManagerWrapper"):
        super_admin_result = self.rbac_handler.check_super_admin()
        
        # Access the count value correctly from the tuple
        if super_admin_result and super_admin_result[0][0] > 0:
            return jsonify({'message': 'User is a super admin', 'is_super_admin': True}), 200
        else:
            return jsonify({'message': 'User is not a super admin', 'is_super_admin': False}), 200

        
    def get_super_admins(self:"RbacManagerWrapper"):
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
        data = request.get_json()
        user_id = data.get("user_id")
        username = data.get("email_id")
        result = self.rbac_handler.edit_super_admin(user_id,username)
        if result:
            return jsonify({"message": "super admin edited successfully"}), 200
        else:
            return jsonify({"message": "Failed to edit super admin"}), 200
    
    def delete_super_admin(self:"RbacManagerWrapper"):
        data = request.get_json()
        user_id = data.get("user_id")
        result = self.rbac_handler.delete_super_admin(user_id)
        if result:
            return jsonify({"message": "super admin deleted successfully"}), 200
        else:
            return jsonify({"message": "Failed to delete super admin"}), 200
    
    def permitted_regulators(self:"RbacManagerWrapper"):
        result = self.rbac_handler.permitted_regulators()
        if result is None:
            return jsonify({"regulators": []}), 200
      
        return jsonify({"regulators": result}), 200
    
    def select_regulator_access(self:"RbacManagerWrapper"):
        result = self.rbac_handler.select_regulator_access()
        
        if result is None:
            return jsonify({"regulators": []}), 200
        
        # Returning the flat list of regulators
        return jsonify(result), 200
    
   