from datetime import datetime
from backend.functional_blocks.state_db_manager import DZStateDBManager
from dateutil.relativedelta import relativedelta  # Import relativedelta for date calculations

# select_input_tokens_query = "SELECT input_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
# update_input_tokens_query = "UPDATE audit_llm_metering2 SET input_tokens = {new_count} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}' "
# insert_input_tokens_query = "INSERT INTO audit_llm_metering2 (user_id, date, input_tokens) VALUES ('{login_user_id}', '{timestamp}', {input_tokens_count})"

# select_output_tokens_query = "SELECT output_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
# update_output_tokens_query = "UPDATE audit_llm_metering2 SET output_tokens = {new_count} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
# insert_output_tokens_query = "INSERT INTO audit_llm_metering2 (user_id, date, output_tokens) VALUES ('{login_user_id}', '{timestamp}', {output_tokens_count})"

# select_question_count_query = "SELECT questions_count FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
# update_question_count_query = "UPDATE audit_llm_metering2 SET questions_count = {new_count} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
# insert_question_count_query = "INSERT INTO audit_llm_metering2 (user_id, date, questions_count) VALUES ('{login_user_id}', '{timestamp}', {questions_count})"

get_counts_query = "SELECT input_tokens, output_tokens, questions_count, date FROM audit_llm_metering2 WHERE user_id = '{username}'"
get_counts_query_in_timerange = '''
    SELECT input_tokens, output_tokens, questions_count, date 
    FROM audit_llm_metering2 
    WHERE user_id = '{username}' AND date >= '{start_date}'
'''
select_counts_query = "SELECT input_tokens, output_tokens, questions_count FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
update_counts_query = "UPDATE audit_llm_metering2 SET input_tokens = {new_input_tokens}, output_tokens = {new_output_tokens}, questions_count = {new_questions} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
insert_counts_query = "INSERT INTO audit_llm_metering2 (user_id, date, input_tokens, output_tokens, questions_count) VALUES ('{login_user_id}', '{timestamp}', {input_tokens}, {output_tokens}, {questions})"


# get_counts_query = "SELECT input_tokens, output_tokens, questions_count, date FROM audit_llm_metering2 WHERE user_id = '{username}'"
# get_counts_query_in_timerange = '''
#     SELECT input_tokens, output_tokens, questions_count, date 
#     FROM audit_llm_metering2 
#     WHERE user_id = '{username}' AND date >= '{start_date}'
# '''


class DZLLMMeteringManagerHandler:
    def __init__(self, cfg):
        """
        Initializes an instance of LLMMeteringManagerHandler with a StateDBManager for database interactions.
        """
        self.RDBMS_USER_MANAGEMENT_URL = cfg['RDBMS']['USER_MANAGEMENT_URL']
        self.RDBMS_USER_MANAGEMENT_DB = cfg['RDBMS']['USER_MANAGEMENT_DB']
        self.db_manager = DZStateDBManager(self.RDBMS_USER_MANAGEMENT_URL, self.RDBMS_USER_MANAGEMENT_DB)

    def get_counts(self, login_user_id, timestamp):
        """
        Retrieves the counts (input tokens, output tokens, questions) for a user on a specific date.

        Parameters:
        - login_user_id (str): The unique identifier of the user.
        - timestamp (str): The date for which the counts are recorded in the format 'YYYY-MM-DD'.

        Returns:
        - list: A list containing the counts of input tokens, output tokens, and questions.
        """
        select_query = select_counts_query.format(login_user_id=login_user_id, timestamp=timestamp)
        result = self.db_manager.execute_query(select_query)

        # Should be zero if not available
        default_result = [0, 0, 0]
        if result:
            return result[0] or default_result
        else:
            return default_result

    def update_counts(self, login_user_id, input_tokens, output_tokens, questions, timestamp):
        """
        Updates the counts (input tokens, output tokens, questions) for a user on a specific date.

        Parameters:
        - login_user_id (str): The unique identifier of the user.
        - input_tokens (int): The count of input tokens to be added.
        - output_tokens (int): The count of output tokens to be added.
        - questions (int): The count of questions to be added.
        - timestamp (str): The date for which the counts are recorded in the format 'YYYY-MM-DD'.

        Returns:
        - str: A string indicating the success or failure of the operation.
        """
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
    
    
    def get_total_tokens_count_for_user(self,username):
        """
        Retrieves total token counts for a user.

        Parameters:
        - username (str): The username for which token counts are retrieved.

        Returns:
        - list: A list containing input_tokens, output_tokens, questions_count, and date.
        """
        get_tokens= get_counts_query.format(username=username)
        token_counts = self.db_manager.execute_query(get_tokens)
        return token_counts

    # def add_input_token_count(self, login_user_id, input_tokens_count, timestamp):
    #     """
    #     Adds input token count for a user on a specific date.

    #     Parameters:
    #     - login_user_id (str): The unique identifier of the user.
    #     - input_tokens_count (int): The count of input tokens to be added.
    #     - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

    #     Returns:
    #     - str: A string indicating the success or failure of the operation.
    #     """
    #     try:
    #         # select_query = f"SELECT input_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
    #         select_query = select_input_tokens_query.format(login_user_id = login_user_id,timestamp=timestamp)
    #         result = self.db_manager.execute_query(select_query)
    #         print("result input...",result)

    #         if result:
    #             current_count = result[0][0] if result[0][0] is not None else 0
    #             new_count = current_count + input_tokens_count
    #             print("new_count input...",new_count)
    #             # update_query = f"UPDATE audit_llm_metering2 SET input_tokens = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
    #             update_query = update_input_tokens_query.format(new_count = new_count,login_user_id=login_user_id,timestamp=timestamp)
    #             self.db_manager.execute_query(update_query)
    #         else:
    #             # insert_query = f"INSERT INTO audit_llm_metering2 (user_id, date, input_tokens) VALUES ('{login_user_id}', '{timestamp}', {input_tokens_count})"
    #             insert_query = insert_input_tokens_query.format(login_user_id=login_user_id,timestamp=timestamp,input_tokens_count=input_tokens_count)
    #             self.db_manager.execute_query(insert_query)

    #         return "Success"
    #     except Exception as e:
    #         print(f"Error adding input token count: {e}")
    #         return "Failure"



    # def add_output_token_count(self, login_user_id, output_tokens_count, timestamp):
    #     """
    #     Adds output token count for a user on a specific date.

    #     Parameters:
    #     - login_user_id (str): The unique identifier of the user.
    #     - output_tokens_count (int): The count of output tokens to be added.
    #     - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

    #     Returns:
    #     - str: A string indicating the success or failure of the operation.
    #     """
    #     try:
    #         select_query = select_output_tokens_query.format(login_user_id=login_user_id, timestamp=timestamp)
    #         result = self.db_manager.execute_query(select_query)

    #         if result:
    #             current_count = result[0][0] if result[0][0] is not None else 0
    #             new_count = current_count + output_tokens_count
    #             update_query = update_output_tokens_query.format(new_count=new_count, login_user_id=login_user_id, timestamp=timestamp)
    #             self.db_manager.execute_query(update_query)
    #         else:
    #             insert_query = insert_output_tokens_query.format(login_user_id=login_user_id, timestamp=timestamp, output_tokens_count=output_tokens_count)
    #             self.db_manager.execute_query(insert_query)

    #         return "Success"
    #     except Exception as e:
    #         print(f"Error adding output token count: {e}")
    #         return "Failure"

        
    
    # def add_query_count(self, login_user_id, questions_count, timestamp):
    #     """
    #     Adds question count for a user on a specific date.

    #     Parameters:
    #     - login_user_id (str): The unique identifier of the user.
    #     - questions_count (int): The count of questions to be added.
    #     - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

    #     Returns:
    #     - str: A string indicating the success or failure of the operation.
    #     """
    #     try:
    #         # select_query = f"SELECT questions_count FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
    #         select_query = select_question_count_query.format(login_user_id=login_user_id,timestamp=timestamp)
    #         result = self.db_manager.execute_query(select_query)
    #         print("result query...",result)

    #         if result:
    #             current_count = result[0][0] if result[0][0] is not None else 0
    #             new_count = current_count + questions_count
    #             print("new_count query...",new_count)
    #             # update_query = f"UPDATE audit_llm_metering2 SET questions_count = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
    #             update_query = update_question_count_query.format(new_count = new_count,login_user_id=login_user_id,timestamp=timestamp)

    #             self.db_manager.execute_query(update_query)
    #         else:
    #             # insert_query = f"INSERT INTO audit_llm_metering2 (user_id, date, questions_count) VALUES ('{login_user_id}', '{timestamp}', {questions_count})"
    #             insert_query = insert_question_count_query.format(login_user_id=login_user_id,timestamp=timestamp,questions_count=questions_count)

    #             self.db_manager.execute_query(insert_query)

    #         return "Success"
    #     except Exception as e:
    #         print(f"Error adding input token count: {e}")
    #         return "Failure"
        
    # def get_total_tokens_count_for_user(self,username):
    #     """
    #     Retrieves total token counts for a user.

    #     Parameters:
    #     - username (str): The username for which token counts are retrieved.

    #     Returns:
    #     - list: A list containing input_tokens, output_tokens, questions_count, and date.
    #     """
    #     get_tokens= get_counts_query.format(username=username)
    #     token_counts = self.db_manager.execute_query(get_tokens)
    #     return token_counts
    
    def get_tokens_count_for_user_in_timerange(self, username, time_range=None):
        """
        Retrieves token counts for a user within a specific time range.

        Parameters:
        - username (str): The username for which token counts are retrieved.
        - time_range (str): Optional. The time range for which counts are retrieved ('last_3_months', 'last_6_months', 'current_month').

        Returns:
        - list: A list containing input_tokens, output_tokens, questions_count, and date.
        """
        if time_range:
            if time_range == 'last_3_months':
                start_date = datetime.now() - relativedelta(months=3)
            elif time_range == 'last_6_months':
                start_date = datetime.now() - relativedelta(months=6)
            elif time_range == 'current_month':
                start_date = datetime(datetime.now().year, datetime.now().month, 1)
            else:
                raise ValueError("Invalid time range")

            # Convert start_date to string in the format expected by your database
            start_date_str = start_date.strftime("%Y-%m-%d %H:%M:%S")

            select_query = get_counts_query_in_timerange.format(username=username, start_date=start_date_str)
            return self.db_manager.execute_query(select_query)
        else:
            return self.get_total_tokens_count_for_user(username)

    


