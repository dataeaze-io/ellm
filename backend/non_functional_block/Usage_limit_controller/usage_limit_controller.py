from backend.non_functional_block.Usage_limit_controller.usage_limit_controller_handler import DZUsageLimitControllerHandler
from flask import jsonify

class DZUsageLimitController:
    def __init__(self, session,app,cfg):
        """
        Initializes the UsageLimitControllerWrapper with a UsageLimitControllerHandler instance.
        """
        self.app = app
        self.session=session
        self.usage_limit_controller = DZUsageLimitControllerHandler(cfg)  # Assuming this class is properly defined
        self.register_routes()

    def register_routes(self):
        """Registers routes for handling API endpoints."""
        # self.app.add_url_rule('/dz/assistant/usage_limit_controller/get_plans_list', 'get_plans_list',self.get_plans_list, methods=['GET'])
        self.app.route('/dz/assistant/usage_limit_controller/get_plans_list')(self.get_plans_list)
        # self.app.add_url_rule('/dz/assistant/usage_limit_controller/get_user_current_plan', 'get_user_current_plan',self.get_user_current_plan, methods=['GET'])
        self.app.route('/dz/assistant/usage_limit_controller/get_user_current_plan')(self.get_user_current_plan)
        # self.app.add_url_rule('/dz/assistant/usage_limit_controller/get_user_plan_usage', 'get_user_plan_usage',self.get_user_plan_usage, methods=['GET'])
        self.app.route('/dz/assistant/usage_limit_controller/get_user_plan_usage')(self.get_user_plan_usage)
        # self.app.add_url_rule('/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user', 'check_plan_limit_reached_for_user',self.check_plan_limit_reached_for_user, methods=['GET'])
        self.app.route('/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user')(self.check_plan_limit_reached_for_user)


    def upsert_user_plan(self, user_id, plan_id):
        """
        Updates or inserts a user's plan into the system.

        Parameters:
        - user_id (str): The ID of the user.
        - plan_id (str): The ID of the plan.

        Returns:
        - dict: A dictionary containing success status and a message.
        """
        try:
            self.usage_limit_controller.upsert_user_plan(user_id, plan_id)
            return {'success': True, 'message': 'User plan successfully updated.'}
        except ValueError as e:
            return {'success': False, 'message': str(e)}


    

#-----usage limit controller api-------------------
    def get_plans_list(self):
        """
        Retrieves the list of available plans.

        Returns:
            Response: JSON response containing the list of available plans.
        """
        plans_list = self.usage_limit_controller.get_plans_list()
        print(plans_list)
        return jsonify(plans_list)

    
    def get_user_current_plan(self):
        """
        Retrieves the current plan of a user.

        Returns:
            Response: JSON response containing the current plan of the user.
        """

        username = self.session.get('profile', {}).get('email')
        if not username:
            # Handle the case when user_id is not present in the session
            return jsonify({"error": "User ID not found in session"}), 400
        user_current_plan = self.usage_limit_controller.get_user_current_plan(username)
        if not user_current_plan:
            # Handle the case when the user does not have a current plan
            return jsonify({"message": "User does not have a current plan"}), 404
        return jsonify(user_current_plan)

    
    def get_user_plan_usage(self):
        """
        Retrieves the usage of a user's plan.

        Returns:
            Response: JSON response containing the usage of the user's plan.
        """
        user_id = self.session.get('profile', {}).get('email')
        user_plan_usage = self.usage_limit_controller.get_user_plan_usage(user_id)
        if user_plan_usage:
            res= {
               
                'data': user_plan_usage,
                'message': 'User plan usage retrieved successfully.'
            }
        else:
            res= {'success': False, 'message': 'User plan not found or no usage data available.'}
        return jsonify(res)

    
    def check_plan_limit_reached_for_user(self):
        """
        Checks if a user has reached the limit of their plan.

        Returns:
            Response: JSON response indicating whether the plan limit is reached for the user.
        """
        user_id = self.session.get('profile', {}).get('email')
        plan_limit_reached = self.usage_limit_controller.check_plan_limit_reached_for_user(user_id)
        res = {'data': {'limit_reached': plan_limit_reached}}
        return jsonify(res)

