"""Module for LLMMeteringManagerHandler."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from backend.functional_blocks.state_db_manager import DZStateDBManager
from dateutil.relativedelta import (
    relativedelta,
)
from pytz import timezone
import urllib.parse

if TYPE_CHECKING:
    from dynaconf import Dynaconf

get_counts_query = """SELECT input_tokens, output_tokens,
questions_count, date FROM audit_llm_metering2 WHERE
user_id = '{username}'"""

get_counts_query_in_timerange = """
    SELECT input_tokens, output_tokens, questions_count, date
    FROM audit_llm_metering2
    WHERE user_id = '{username}' AND date >= '{start_date}'
"""
select_counts_query = """SELECT input_tokens, output_tokens,
questions_count FROM audit_llm_metering2 WHERE user_id =
'{login_user_id}' AND DATE(date) = '{timestamp}'"""

update_counts_query = """UPDATE audit_llm_metering2 SET input_tokens =
{new_input_tokens}, output_tokens = {new_output_tokens},
questions_count = {new_questions} WHERE user_id = '{login_user_id}'
AND DATE(date) = '{timestamp}'"""

insert_counts_query = """INSERT INTO audit_llm_metering2
(user_id, date, input_tokens, output_tokens, questions_count)
VALUES ('{login_user_id}', '{timestamp}', {input_tokens}, {output_tokens},
{questions})"""


class DZLLMMeteringManagerHandler:
    """Handler for LLMMeteringManager."""

    def __init__(self: DZLLMMeteringManagerHandler, cfg: Dynaconf) -> None:
        """Initialize an instance of LLMMeteringManagerHandler.

        Parameters
        ----------
        cfg : Dynaconf
            The configuration object containing RDBMS settings.

        """
        rdbms_name = cfg["RDBMS.USER"]["RDBMS_NAME"]
        username = cfg["RDBMS.USER"]["USERNAME"]
        password = cfg["RDBMS_PASSWORD"]["USER_PASSWORD"]
        host = cfg["RDBMS.USER"]["HOST"]
        database_name = cfg["RDBMS.USER"]["DATABASE_NAME"]
        encoded_password = urllib.parse.quote_plus(password)
        self.RDBMS_USER_MANAGEMENT_URL = f"{rdbms_name}://{username}:{encoded_password}@{host}"
        self.RDBMS_USER_MANAGEMENT_DB = database_name

        self.db_manager = DZStateDBManager(self.RDBMS_USER_MANAGEMENT_URL,\
            self.RDBMS_USER_MANAGEMENT_DB)

    def get_counts(self: DZLLMMeteringManagerHandler, login_user_id: str,\
        timestamp: str) -> list:
        """Retrieve the counts for a user on a specific date.

        Parameters
        ----------
        login_user_id : str
            The unique identifier of the user.
        timestamp : str
            The date for which the counts are recorded in the format 'YYYY-MM-DD'.

        Returns
        -------
        list
            A list containing the counts of input tokens, output tokens, and questions.

        """
        select_query = select_counts_query.format(login_user_id=login_user_id,\
            timestamp=timestamp)
        result = self.db_manager.execute_query(select_query)

        # Should be zero if not available
        default_result = [0, 0, 0]
        if result:
            return result[0] or default_result

        return default_result

    def update_counts(self: DZLLMMeteringManagerHandler,
                  login_user_id: str,
                  input_tokens: int,
                  output_tokens: int,
                  **kwargs: dict) -> str:
        """Update the counts for a user on a specific date.

        Parameters
        ----------
        login_user_id : str
            The unique identifier of the user.
        input_tokens : int
            The count of input tokens to be added.
        output_tokens : int
            The count of output tokens to be added.
        kwargs : dict
            Other optional keyword arguments
            'questions', and 'timestamp

        Returns
        -------
        str
            A string indicating the success or failure of the operation.

        """
        questions=kwargs.get("questions",0)
        timestamp=kwargs.get("timestamp",datetime.now(timezone("Asia/Kolkata")).date())
        current_counts = self.get_counts(login_user_id, timestamp)
        new_input_tokens = current_counts[0] + input_tokens
        new_output_tokens = current_counts[1] + output_tokens
        new_questions = current_counts[2] + questions

        if any(current_counts):
            # update existing row
            update_query = update_counts_query.format(new_input_tokens=new_input_tokens,
                                                    new_output_tokens=new_output_tokens,
                                                    new_questions=new_questions,
                                                    login_user_id=login_user_id,
                                                    timestamp=timestamp)
            self.db_manager.execute_query(update_query)
        else:
            # insert new row
            insert_query = insert_counts_query.format(login_user_id=login_user_id,
                                                    timestamp=timestamp,
                                                    input_tokens=input_tokens,
                                                    output_tokens=output_tokens,
                                                    questions=questions)
            self.db_manager.execute_query(insert_query)

        return "Success"


    def get_total_tokens_count_for_user(self: DZLLMMeteringManagerHandler,\
        username: str) -> list:
        """Retrieve total token counts for a user.

        Parameters
        ----------
        username : str
            The username for which token counts are retrieved.

        Returns
        -------
        list
            A list containing input_tokens, output_tokens, questions_count, and date.

        """
        get_tokens = get_counts_query.format(username=username)
        return self.db_manager.execute_query(get_tokens)


    def get_tokens_count_for_user_in_timerange(self: DZLLMMeteringManagerHandler,
                                               username: str,
                                               time_range: str | None\
                                                   = None) ->list[Any] | None:
        """Retrieve token counts for a user within a specific time range.

        Parameters
        ----------
        username : str
            The username for which token counts are retrieved.
        time_range : str, optional
            The time range for which counts are
            retrieved ('last_3_months', 'last_6_months',
            'current_month').

        Returns
        -------
        list
            A list containing input_tokens, output_tokens, questions_count, and date.

        """
        if time_range:
            current_datetime = datetime.now(timezone("Asia/Kolkata"))
            if time_range == "last_3_months":
                start_date = current_datetime - relativedelta(months=3)
            elif time_range == "last_6_months":
                start_date = current_datetime - relativedelta(months=6)
            elif time_range == "current_month":
                start_date = datetime(current_datetime.year,
                                      current_datetime.month,
                                      1,
                                      tzinfo=timezone("Asia/Kolkata"))
            else:
                error_message = "Invalid time range"
                raise ValueError(error_message)

            # Convert start_date to string in the format expected by DB
            start_date_str = start_date.strftime("%Y-%m-%d %H:%M:%S")

            select_query = (get_counts_query_in_timerange
                            .format(username=username, start_date=start_date_str))

            return self.db_manager.execute_query(select_query)

        return None
