"""class for usage limit controller handler."""

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dynaconf import Dynaconf
import urllib.parse

get_plan_query = """
            SELECT pm.plan_id, pm.plan_name,
            pd.limiting_kpi, pd.limit_kpi_value
            FROM cfg_plans_master pm
            JOIN cfg_plan_details pd
            ON pm.plan_id = pd.plan_id
        """
upsert_plan_exist_query = """SELECT 1 FROM cfg_plans_master
                            WHERE plan_id = {plan_id}"""
upsert_plan_upsert_query = """
            INSERT INTO cfg_user_plan_mapping
            (user_id, plan_id)
            VALUES ('{user_id}',
            '{plan_id}')
            ON CONFLICT (user_id)
            DO UPDATE SET plan_id = '{plan_id}'
        """
get_user_current_plan_query = """
            SELECT pm.plan_id, pm.plan_name,
            pd.limiting_kpi, pd.limit_kpi_value
            FROM cfg_user_plan_mapping upm
            JOIN cfg_plans_master pm
            ON upm.plan_id = pm.plan_id
            JOIN cfg_plan_details pd
            ON pm.plan_id = pd.plan_id
            WHERE upm.user_id = '{user_id}'
        """
get_user_plan_usage_query = """
                SELECT SUM({metric_name})
                FROM audit_llm_metering2
                WHERE user_id = '{user_id}';
            """
check_plan_limit_reached_query = """
                SELECT COALESCE(SUM(questions_count),
                0) AS total_questions_count
                FROM audit_llm_metering2
                WHERE user_id = '{user_id}'
            """
plan_reached_limits_query = """
                SELECT COALESCE(SUM(pd.limit_kpi_value),
                0) AS total_limit_kpi_value
                FROM cfg_plan_details pd
                JOIN cfg_user_plan_mapping upm
                ON pd.plan_id = upm.plan_id
                WHERE upm.user_id = '{user_id}'
            """

class DZUsageLimitControllerHandler:
    """class of DZUsageLimitControllerHandler."""

    def __init__(self: "DZUsageLimitControllerHandler",cfg: Dynaconf) -> None:
        """Initialize a UsageLimitControllerHandler object.

        Parameters
        ----------
        cfg : dict
            Configuration dictionary containing RDBMS information.

        Attributes
        ----------
            RDBMS_USER_MANAGEMENT_URL : str
                The URL for accessing the RDBMS user management system.
            RDBMS_USER_MANAGEMENT_DB : str
                The name of the database used for user management.
            db_manager: DZStateDBManager
                The database manager object for
                interacting with the user management database.

        Returns
        -------
            None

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

    def get_plans_list(self: "DZUsageLimitControllerHandler") -> list:
        """Retrieve a list of plans from the database.

        Returns
        -------
        list
            A list of dictionaries representing plans.

        """
        results = self.db_manager.execute_query(get_plan_query)
        return [dict(row._asdict()) for row in results]

    def upsert_user_plan(self: "DZUsageLimitControllerHandler",
                     user_id: int,
                     plan_id: int) -> None:
        """Update or inserts a user's plan into the system.

        Parameters
        ----------
        user_id : int
            The ID of the user.
        plan_id : int
            The ID of the plan.

        Returns
        -------
        None

        """
        # Check if the plan exists
        plan_exists_query = upsert_plan_exist_query.format(plan_id=plan_id)
        plan_exists = self.db_manager.execute_query(plan_exists_query)

        if not plan_exists:
            error_message = (
                f"Plan ID {plan_id} does not exist in cfg_plans_master")
            raise ValueError(error_message)
        upsert_query = upsert_plan_upsert_query.format(user_id=user_id, plan_id=plan_id)
        self.db_manager.execute_query(upsert_query)


    def get_user_current_plan(self: "DZUsageLimitControllerHandler",
                              user_id: int) -> list:
        """Retrieve the current plan for a given user.

        Parameters
        ----------
        user_id : int
            The ID of the user.

        Returns
        -------
        list
            A list of dictionaries representing the user's current plan.

        """
        # Get current plan_id for given user_id
        sql_query = get_user_current_plan_query.format(user_id=user_id)
        results = self.db_manager.execute_query(sql_query)
        return  [dict(row._asdict()) for row in results]

    def get_user_plan_usage(self: "DZUsageLimitControllerHandler",
                            user_id: int) -> dict:
        """Retrieve the usage details for a user's plan.

        Parameters
        ----------
        user_id : int
            The ID of the user.

        Returns
        -------
        dict
            A dictionary containing user, plan, and usage details.

        """
        user_plan = self.get_user_current_plan(user_id)
        if user_plan:
            plan_id = user_plan[0]["plan_id"] #unpacking the tuple
            plan_name = user_plan[0]["plan_name"]
            metric_name = user_plan[0].get("limiting_kpi", None)
            sql_query = get_user_plan_usage_query.format(metric_name=metric_name,
                                                         user_id = user_id)
            metric_usage_value = self.db_manager.execute_query(sql_query)
            plan_usage = {
                 "metric_name": metric_name,
                 "metric_usage_value":
                     metric_usage_value[0][0] if metric_usage_value else None,

            }
            return {
                "user_id": user_id,
                "plan_id": plan_id,
                "plan_name": plan_name,
                "plan_usage": plan_usage,

            }

        return None

    def check_plan_limit_reached_for_user(self: "DZUsageLimitControllerHandler",
                                          user_id: int) -> bool:
        """Check if a user has reached the limits of their plan.

        Parameters
        ----------
        user_id : int
            The ID of the user.

        Returns
        -------
        bool
            True if the user has reached the limits, False otherwise.

        """
        user_plan = self.get_user_current_plan(user_id)

        if user_plan:
            # Get metric values from Metering module without using parameterized query
            sql_query = check_plan_limit_reached_query.format(user_id=user_id)
            metric_usage_value = self.db_manager.execute_query(sql_query)[0][0]
            plan_limits_query = plan_reached_limits_query.format(user_id=user_id)
            total_limit_kpi_value = (self.db_manager.
                                     execute_query(plan_limits_query)
                                     [0][0])
            return metric_usage_value >= total_limit_kpi_value
        return False

