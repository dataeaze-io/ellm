import datetime
from app.non_functional_block.metering.llm_metering_manager_handler import LLMMeteringManagerHandler

class LLMMeteringManagerWrapper:
    def __init__(self):
        self.metering = LLMMeteringManagerHandler()
        
    def add_input_token_count(self, login_user_id, input_tokens_count, timestamp):
        return self.metering.add_input_token_count(login_user_id, input_tokens_count, timestamp)

    def add_output_token_count(self, login_user_id, output_tokens_count, timestamp):
        return self.metering.add_output_token_count(login_user_id, output_tokens_count, timestamp)
        
    
    def add_query_count(self, login_user_id, questions_count, timestamp):
        return self.metering.add_query_count(login_user_id, questions_count, timestamp)



