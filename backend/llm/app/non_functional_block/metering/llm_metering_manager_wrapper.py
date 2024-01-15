from app.non_functional_block.metering.llm_metering_manager_handler import LLMMeteringManagerHandler
from app.non_functional_block.metering.tokens_counter import TokenCounter
import app.config.config as cfg
token_counter = TokenCounter(model_name=cfg.GPT_MODEL,api_key=cfg.OPENAI_API_KEY)


class LLMMeteringManagerWrapper:
    def __init__(self):
        """
        Initializes an instance of LLMMeteringManagerWrapper with an LLMMeteringManagerHandler and a TokenCounter.
        """
        self.metering = LLMMeteringManagerHandler()
        
    def add_input_token_count(self, login_user_id, input_tokens_count, timestamp):
        """
        Adds the count of input tokens for a user on a specific date.

        Parameters:
        - login_user_id (str): The unique identifier of the user.
        - input_tokens_count (int): The count of input tokens to be added.
        - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

        Returns:
        - str: A string indicating the success or failure of the operation.
        """
        return self.metering.add_input_token_count(login_user_id, input_tokens_count, timestamp)

    def add_output_token_count(self, login_user_id, output_tokens_count, timestamp):
        """
        Adds the count of output tokens for a user on a specific date.

        Parameters:
        - login_user_id (str): The unique identifier of the user.
        - output_tokens_count (int): The count of output tokens to be added.
        - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

        Returns:
        - str: A string indicating the success or failure of the operation.
        """
        return self.metering.add_output_token_count(login_user_id, output_tokens_count, timestamp)
        
    
    def add_query_count(self, login_user_id, questions_count, timestamp):
        """
        Adds the count of questions for a user on a specific date.

        Parameters:
        - login_user_id (str): The unique identifier of the user.
        - questions_count (int): The count of questions to be added.
        - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

        Returns:
        - str: A string indicating the success or failure of the operation.
        """
        return self.metering.add_query_count(login_user_id, questions_count, timestamp)
    
    def get_counts(self,user_input,response,username,current_date,question_count):
        """
        Calculates and updates token counts based on user and assistant inputs.

        Parameters:
        - user_input (str): The user's input.
        - assistant_response (str): The assistant's response.
        - username (str): The username of the user.
        - current_date (str): The current date in the format 'YYYY-MM-DD'.
        - question_count (int): The current count of questions.

        Returns:
        - None
        """
        try:
            if not user_input.startswith("@") and not user_input.startswith("/"):
                input_tokens_count = token_counter.count_tokens(user_input)
                print("input count: ",input_tokens_count)
                self.metering.add_input_token_count(username, input_tokens_count, current_date)
                question_count += 1

        
                output_tokens_count = token_counter.count_tokens(response[0])
                self.metering.add_output_token_count(username,output_tokens_count,current_date)
                print("output count: ",output_tokens_count)
            

            print("question count = ",question_count)

            self.metering.add_query_count(username,question_count,current_date)
        except Exception as e:
            print(f"An error occurred while calculating counts: {str(e)}")
            
    def get_data(self, data):
        """
        Processes data retrieved from the database and formats it for response.

        Parameters:
        - data (list): The data retrieved from the database.

        Returns:
        - list: A list containing dictionaries with formatted data.
        """
        if data is not None:
            response = []
            for item in data:
                input_tokens = item[0] if item[0] is not None else 0
                output_tokens = item[1] if item[1] is not None else 0

                response.append({
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "question_count": item[2],
                    "total_count": input_tokens + output_tokens,
                    "date": str(item[3])
                })

            print(response,"**************")
            return response   # This should be outside the 'for' loop
        else:
            return ({'error': 'Data not found for the user'}), 404 
        
    
    def get_total_tokens_count_for_user(self,username):
        """
        Retrieves and formats total token counts for a user.

        Parameters:
        - username (str): The username for which token counts are retrieved.

        Returns:
        - list: A list containing dictionaries with formatted data.
        """
        
        data = self.metering.get_total_tokens_count_for_user(username)
        print(".................",data)
        return self.get_data(data)  # Need to return the result from 'get_data()'
     
         
        
    def get_tokens_count_for_user_in_timerange(self,username,timerange):
        """
        Retrieves and formats token counts for a user within a specific time range.

        Parameters:
        - username (str): The username for which token counts are retrieved.
        - timerange (str): The time range for which counts are retrieved ('last_3_months', 'last_6_months', 'current_month').

        Returns:
        - list: A list containing dictionaries with formatted data.
        """
        data = self.metering.get_tokens_count_for_user_in_timerange(username,timerange)
        return self.get_data(data)  # Need to return the result from 'get_data()'


