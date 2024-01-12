import datetime
from app.core.state_db_manager import StateDBManager

# select_input_tokens_query = "SELECT input_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
# update_input_tokens_query = "UPDATE audit_llm_metering2 SET input_tokens = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
# insert_input_tokens_query = "INSERT INTO audit_llm_metering2 (user_id, date, input_tokens) VALUES ('{login_user_id}', '{timestamp}', {input_tokens_count})"
# select_output_tokens_query = "SELECT output_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
# update_output_tokens_query = "UPDATE audit_llm_metering2 SET output_tokens = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
# insert_output_tokens_query = "INSERT INTO audit_llm_metering2 (user_id, date, output_tokens) VALUES ('{login_user_id}', '{timestamp}', {output_tokens_count})"
# select_question_count_query = "SELECT questions_count FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
# update_question_count_query = "UPDATE audit_llm_metering2 SET questions_count = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
# insert_question_count_query = "INSERT INTO audit_llm_metering2 (user_id, date, questions_count) VALUES ('{login_user_id}', '{timestamp}', {questions_count})"

select_input_tokens_query = "SELECT input_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
update_input_tokens_query = "UPDATE audit_llm_metering2 SET input_tokens = {new_count} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
insert_input_tokens_query = "INSERT INTO audit_llm_metering2 (user_id, date, input_tokens) VALUES ('{login_user_id}', '{timestamp}', {input_tokens_count})"
select_output_tokens_query = "SELECT output_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
update_output_tokens_query = "UPDATE audit_llm_metering2 SET output_tokens = {new_count} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
insert_output_tokens_query = "INSERT INTO audit_llm_metering2 (user_id, date, output_tokens) VALUES ('{login_user_id}', '{timestamp}', {output_tokens_count})"
select_question_count_query = "SELECT questions_count FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
update_question_count_query = "UPDATE audit_llm_metering2 SET questions_count = {new_count} WHERE user_id = '{login_user_id}' AND DATE(date) = '{timestamp}'"
insert_question_count_query = "INSERT INTO audit_llm_metering2 (user_id, date, questions_count) VALUES ('{login_user_id}', '{timestamp}', {questions_count})"


class LLMMeteringManagerHandler:
    def __init__(self):
        self.db_manager = StateDBManager('postgresql://postgres:postgresPass@35.192.113.126', 'bankereaze')
        
    def add_input_token_count(self, login_user_id, input_tokens_count, timestamp):
        try:
            # select_query = f"SELECT input_tokens FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
            select_query = select_input_tokens_query.format(login_user_id = login_user_id,timestamp=timestamp)
            result = self.db_manager.execute_query(select_query)
            print("result input...",result)

            if result:
                current_count = result[0][0] if result[0][0] is not None else 0
                new_count = current_count + input_tokens_count
                print("new_count input...",new_count)
                # update_query = f"UPDATE audit_llm_metering2 SET input_tokens = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
                update_query = update_input_tokens_query.format(new_count = new_count,login_user_id=login_user_id,timestamp=timestamp)
                self.db_manager.execute_query(update_query)
            else:
                # insert_query = f"INSERT INTO audit_llm_metering2 (user_id, date, input_tokens) VALUES ('{login_user_id}', '{timestamp}', {input_tokens_count})"
                insert_query = insert_input_tokens_query.format(login_user_id=login_user_id,timestamp=timestamp,input_tokens_count=input_tokens_count)
                self.db_manager.execute_query(insert_query)

            return "Success"
        except Exception as e:
            print(f"Error adding input token count: {e}")
            return "Failure"



    def add_output_token_count(self, login_user_id, output_tokens_count, timestamp):
        try:
            select_query = select_output_tokens_query.format(login_user_id=login_user_id, timestamp=timestamp)
            result = self.db_manager.execute_query(select_query)

            if result:
                current_count = result[0][0] if result[0][0] is not None else 0
                new_count = current_count + output_tokens_count
                update_query = update_output_tokens_query.format(new_count=new_count, login_user_id=login_user_id, timestamp=timestamp)
                self.db_manager.execute_query(update_query)
            else:
                insert_query = insert_output_tokens_query.format(login_user_id=login_user_id, timestamp=timestamp, output_tokens_count=output_tokens_count)
                self.db_manager.execute_query(insert_query)

            return "Success"
        except Exception as e:
            print(f"Error adding output token count: {e}")
            return "Failure"

        
    
    def add_query_count(self, login_user_id, questions_count, timestamp):
        try:
            # select_query = f"SELECT questions_count FROM audit_llm_metering2 WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
            select_query = select_question_count_query.format(login_user_id=login_user_id,timestamp=timestamp)
            result = self.db_manager.execute_query(select_query)
            print("result query...",result)

            if result:
                current_count = result[0][0] if result[0][0] is not None else 0
                new_count = current_count + questions_count
                print("new_count query...",new_count)
                # update_query = f"UPDATE audit_llm_metering2 SET questions_count = {new_count} WHERE user_id = '{login_user_id}' AND date = '{timestamp}'"
                update_query = update_question_count_query.format(new_count = new_count,login_user_id=login_user_id,timestamp=timestamp)

                self.db_manager.execute_query(update_query)
            else:
                # insert_query = f"INSERT INTO audit_llm_metering2 (user_id, date, questions_count) VALUES ('{login_user_id}', '{timestamp}', {questions_count})"
                insert_query = insert_question_count_query.format(login_user_id=login_user_id,timestamp=timestamp,questions_count=questions_count)

                self.db_manager.execute_query(insert_query)

            return "Success"
        except Exception as e:
            print(f"Error adding input token count: {e}")
            return "Failure"



# # Example usage:
# # if __name__ == '__main__':
# #     metering_manager = LLMMeteringManager()
# #     # current_date = datetime.datetime.now().date() # Modified timestamp formatting
# #     current_date = "2023-12-29"
# #     result = metering_manager.add_input_token_count("vaishnavi.avhad", 40, current_date)
#     result2 = metering_manager.add_output_token_count("vaishnavi.avhad", 40, current_date)
#     result3 = metering_manager.add_query_count("vaishnavi.avhad", 40, current_date)

#     # print(result)
#     print(result2)
#     print(result3)



