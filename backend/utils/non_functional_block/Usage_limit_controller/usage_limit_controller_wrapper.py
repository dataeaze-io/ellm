from utils.non_functional_block.Usage_limit_controller.usage_limit_controller_handler import DZUsageLimitControllerHandler

class DZUsageLimitControllerWrapper:
    def __init__(self):
        """
        Initializes the UsageLimitControllerWrapper with a UsageLimitControllerHandler instance.
        """
        self.usage_limit_controller = DZUsageLimitControllerHandler()  # Assuming this class is properly defined

    def get_plans_list(self):
        """
        Retrieves a list of plans available in the system.

        Parameters:
        - None

        Returns:
        - list: A list of dictionaries representing plans.
        """
        return self.usage_limit_controller.get_plans_list()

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

    def get_user_current_plan(self, user_id):
        """
        Retrieves the current plan for a given user.

        Parameters:
        - user_id (str): The ID of the user.

        Returns:
        - list: A list of dictionaries representing the user's current plan.
        """
        return self.usage_limit_controller.get_user_current_plan(user_id)

    def get_user_plan_usage(self, user_id):
        """
        Retrieves the usage details for a user's plan.

        Parameters:
        - user_id (str): The ID of the user.

        Returns:
        - dict: A dictionary containing user, plan, and usage details.
        """
        user_plan_usage = self.usage_limit_controller.get_user_plan_usage(user_id)

        if user_plan_usage:
            return {
               
                'data': user_plan_usage,
                'message': 'User plan usage retrieved successfully.'
            }
        else:
            return {'success': False, 'message': 'User plan not found or no usage data available.'}

    def check_plan_limit_reached_for_user(self, user_id):
        """
        Checks if a user has reached the limits of their plan.

        Parameters:
        - user_id (str): The ID of the user.

        Returns:
        - dict: A dictionary containing the limit reached status.
        """
        plan_limit_reached = self.usage_limit_controller.check_plan_limit_reached_for_user(user_id)

        return {'data': {'limit_reached': plan_limit_reached}}

