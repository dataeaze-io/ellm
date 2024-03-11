from backend.non_functional_block.metering.llm_metering_manager_handler import DZLLMMeteringManagerHandler
from backend.non_functional_block.metering.tokens_counter import DZTokenCounter
from datetime import datetime
from flask import request, jsonify


class DZLLMMeteringManager:
    def __init__(self, cfg, app, session):
        """
        Initializes an instance of LLMMeteringManagerWrapper with an LLMMeteringManagerHandler and a TokenCounter.
        """ 
        self.session = session
        self.app = app                 
        self.cfg = cfg
        self.GENERATOR_NAME = 'gpt-3.5-turbo-16k'
        self.GENERATOR_API_KEY = cfg['ON_PREMISE']['OPENAI_API_KEY']
        self.token_counter = DZTokenCounter(model_name=self.GENERATOR_NAME,api_key=self.GENERATOR_API_KEY)
        self.metering = DZLLMMeteringManagerHandler(cfg=cfg)
        self.register_routes()

    def register_routes(self):
        """Registers routes for handling API endpoints."""
        # self.app.add_url_rule("/dz/assistant/metering/get_total_tokens_count_for_user", 'get_total_tokens_count_for_user',self.get_total_tokens_count_for_user, methods=['GET'])
        self.app.route("/dz/assistant/metering/get_total_tokens_count_for_user",  methods=['GET'])(self.get_total_tokens_count_for_user)
        # self.app.add_url_rule("/dz/assistant/metering/get_tokens_count_for_user_in_timerange", 'get_tokens_count_for_user_in_timerange',self.get_tokens_count_for_user_in_timerange, methods=['GET'])
        self.app.route("/dz/assistant/metering/get_tokens_count_for_user_in_timerange",methods=['GET'])(self.get_tokens_count_for_user_in_timerange)


    def get_counts(self,login_user_id, timestamp):
        """
        Retrieves the counts (input tokens, output tokens, questions) for a user on a specific date.

        Parameters:
        - login_user_id (str): The unique identifier of the user.
        - timestamp (str): The date for which the counts are recorded in the format 'YYYY-MM-DD'.

        Returns:
        - list: A list containing the counts of input tokens, output tokens, and questions.
        """
        result = self.metering.get_counts(login_user_id,timestamp)
        return result
    
        
    def update_counts(self, user_input, response, username):
        """
        Calculates and updates token counts based on user and assistant inputs.

        Parameters:
        - user_input (str): The user's input.
        - response (str): The assistant's response.
        - username (str): The username of the user.

        Returns:
        - None
        """
        try:
            timestamp = datetime.now().date()
            input_tokens_count = self.token_counter.count_tokens(user_input)
            print("....................",input_tokens_count,flush=True)
            question_count = 1
            # Check if the response is a string or a list
            # if isinstance(response, str):
            output_tokens_count =  self.token_counter.count_tokens(response)
            print("................",output_tokens_count,flush=True)
            # elif isinstance(response, tuple) and len(response) > 0:
            #     output_tokens_count =  self.token_counter.count_tokens(response[0])
            # else:
            #     output_tokens_count = 0  # Set according to your needs

            self.metering.update_counts(username, input_tokens_count, output_tokens_count, question_count, timestamp)
        except Exception as e:
            print(f"An error occurred while calculating counts: {str(e)}")
        
    def __call__(self, user_input, response, username):
        """
        Allows calling the Meter object directly.

        Parameters:
        - user_input (str): The user's input.
        - response (str): The assistant's response.
        - username (str): The username of the user.

        Returns:
        - None
        """
        return self.update_counts(user_input, response, username)
            
    def format_database_data(self, data):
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

            return response   # This should be outside the 'for' loop
        else:
            return ({'error': 'Data not found for the user'}), 404 


    # def add_input_token_count(self, login_user_id, input_tokens_count, timestamp):
    #     """
    #     Adds the count of input tokens for a user on a specific date.

    #     Parameters:
    #     - login_user_id (str): The unique identifier of the user.
    #     - input_tokens_count (int): The count of input tokens to be added.
    #     - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

    #     Returns:
    #     - str: A string indicating the success or failure of the operation.
    #     """
    #     return self.metering.add_input_token_count(login_user_id, input_tokens_count, timestamp)

    # def add_output_token_count(self, login_user_id, output_tokens_count, timestamp):
    #     """
    #     Adds the count of output tokens for a user on a specific date.

    #     Parameters:
    #     - login_user_id (str): The unique identifier of the user.
    #     - output_tokens_count (int): The count of output tokens to be added.
    #     - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

    #     Returns:
    #     - str: A string indicating the success or failure of the operation.
    #     """
    #     return self.metering.add_output_token_count(login_user_id, output_tokens_count, timestamp)
        
    
    # def add_query_count(self, login_user_id, questions_count, timestamp):
    #     """
    #     Adds the count of questions for a user on a specific date.

    #     Parameters:
    #     - login_user_id (str): The unique identifier of the user.
    #     - questions_count (int): The count of questions to be added.
    #     - timestamp (str): The date for which the count is recorded in the format 'YYYY-MM-DD'.

    #     Returns:
    #     - str: A string indicating the success or failure of the operation.
    #     """
    #     return self.metering.add_query_count(login_user_id, questions_count, timestamp)
    
    # def get_counts(self,user_input,response,username):
    #     """
    #     Calculates and updates token counts based on user and assistant inputs.

    #     Parameters:
    #     - user_input (str): The user's input.
    #     - assistant_response (str): The assistant's response.
    #     - username (str): The username of the user.
    #     - current_date (str): The current date in the format 'YYYY-MM-DD'.
    #     - question_count (int): The current count of questions.

    #     Returns:
    #     - None
    #     """
    #     try:
    #         question_count = 0
    #         if not user_input.startswith("@") and not user_input.startswith("/"):
    #             current_date = datetime.now().date()
    #             input_tokens_count = self.token_counter.count_tokens(user_input)
    #             print("input count: ", input_tokens_count)
    #             self.metering.add_input_token_count(username, input_tokens_count, current_date)
    #             question_count += 1

    #             print("response:......", response)

    #             # Check if the response is a string or a list
    #             if isinstance(response, str):
    #                 output_tokens_count = self.token_counter.count_tokens(response)
    #             elif isinstance(response, list) and len(response) > 0:
    #                 output_tokens_count = self.token_counter.count_tokens(response[0])
    #             else:
    #                 output_tokens_count = 0  # Set a default value or handle accordingly

    #             self.metering.add_output_token_count(username, output_tokens_count, current_date)
    #             print("output count: ", output_tokens_count)

    #         print("question count = ", question_count)

    #         self.metering.add_query_count(username, question_count, current_date)
    #     except Exception as e:
    #         print(f"An error occurred while calculating counts: {str(e)}")
            
    # def get_data(self, data):
    #     """
    #     Processes data retrieved from the database and formats it for response.

    #     Parameters:
    #     - data (list): The data retrieved from the database.

    #     Returns:
    #     - list: A list containing dictionaries with formatted data.
    #     """
    #     if data is not None:
    #         response = []
    #         for item in data:
    #             input_tokens = item[0] if item[0] is not None else 0
    #             output_tokens = item[1] if item[1] is not None else 0

    #             response.append({
    #                 "input_tokens": input_tokens,
    #                 "output_tokens": output_tokens,
    #                 "question_count": item[2],
    #                 "total_count": input_tokens + output_tokens,
    #                 "date": str(item[3])
    #             })

    #         print(response,"**************")
    #         return response   # This should be outside the 'for' loop
    #     else:
    #         return ({'error': 'Data not found for the user'}), 404 
        
    
    def get_total_tokens_count_for_user_method(self,username):
        """
        Retrieves and formats total token counts for a user.

        Parameters:
        - username (str): The username for which token counts are retrieved.

        Returns:
        - list: A list containing dictionaries with formatted data.
        """
        
        data = self.metering.get_total_tokens_count_for_user(username)
        print(".................",data)
        return self.format_database_data(data)  # Need to return the result from 'get_data()'
     
         
        
    def get_tokens_count_for_user_in_timerange_method(self,username,timerange):
        """
        Retrieves and formats token counts for a user within a specific time range.

        Parameters:
        - username (str): The username for which token counts are retrieved.
        - timerange (str): The time range for which counts are retrieved ('last_3_months', 'last_6_months', 'current_month').

        Returns:
        - list: A list containing dictionaries with formatted data.
        """
        data = self.metering.get_tokens_count_for_user_in_timerange(username,timerange)
        return self.format_database_data(data)  # Need to return the result from 'get_data()'


# #-----------------metering api ---------------------
    
    def get_total_tokens_count_for_user(self):
        """
        Retrieves the total token count for a user.

        Returns:
            Response: JSON response containing the total token count.
        """
        username = self.session.get('profile', {}).get('email')
        result = self.get_total_tokens_count_for_user_method(username)
        print("resultttt...",result)
        return jsonify(result)

    
    def get_tokens_count_for_user_in_timerange(self):
        """
        Retrieves token count for a user within a specified time range.

        Returns:
            Response: JSON response containing the token count within the specified time range.
        """
        username = self.session.get('profile', {}).get('email')
        timerange = request.args.get('time_range')
        result = self.get_tokens_count_for_user_in_timerange_method(username,timerange)
        return jsonify(result)