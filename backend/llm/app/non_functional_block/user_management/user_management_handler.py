from app.core.state_db_manager import StateDBManager
from datetime import datetime


check_user_query = "SELECT user_id FROM cfg_users WHERE user_name = '{username}';"
insert_user_query = '''
            INSERT INTO cfg_users (user_name, firstname, lastname, creation_ts, login_type)
            VALUES ('{username}', '{firstname}', '{lastname}', '{creation_datetime}', '{login_type}')
        '''
get_user_list_query ='SELECT user_name FROM cfg_users'
get_user_details_query ="SELECT * FROM cfg_users WHERE user_name = '{user_name}'"
update_user_query = """UPDATE cfg_users SET firstname = '{firstname}', lastname = '{lastname}', user_name = '{user_name}', login_type = '{login_type}'
                WHERE user_id = {user_id} """
# check_user_query_update = 'SELECT user_id FROM cfg_users WHERE username = {user_id}'


class UserManagementHandler:
    def __init__(self):
        self.db_manager = StateDBManager('postgresql://postgres:postgresPass@35.192.113.126', 'bankereaze')

    def create_user(self, username, firstname, lastname, login_type):
        # Check if username already exists
        # check_query = f"SELECT user_id FROM cfg_users WHERE user_name = '{username}'"
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        if existing_user:
            return existing_user[0][0]

        # Insert new user
        creation_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(creation_datetime)

        # insert_query = f'''
        #     INSERT INTO cfg_users (user_name, firstname, lastname, creation_ts, login_type)
        #     VALUES ('{username}', '{firstname}', '{lastname}', '{creation_datetime}', '{login_type}')
        # '''
        insert_query = insert_user_query.format(username=username,firstname=firstname,lastname=lastname,creation_datetime=creation_datetime,login_type=login_type)
        new_user_id = self.db_manager.execute_query(insert_query)

        # Return user_id of the newly created user
        return new_user_id if new_user_id else None

    def get_users_list(self):
        # query = 'SELECT user_name FROM cfg_users'
        users_list = [row[0] for row in self.db_manager.execute_query(get_user_list_query)]
        print('users_list: ',users_list)
        return users_list

    def get_user_details(self, user_name):
        # query = f'SELECT * FROM cfg_users WHERE user_id = {user_id}'
        query = get_user_details_query.format(user_name=user_name)
        user_details = self.db_manager.execute_query(query)
        print("user_details: ",user_details[0] if user_details else None)
        return user_details[0] if user_details else None
    

        
    def upsert_user(self, username, firstname, lastname,login_type):
        # Check if the user_id already exists
        # check_query = f'SELECT user_id FROM cfg_users WHERE username = {username}'
        check_query = check_user_query.format(username=username)
        existing_user = self.db_manager.execute_query(check_query)
        print(existing_user)

        if existing_user:
            try:
                # Update the existing user
                # update_query = f"""UPDATE cfg_users SET firstname = '{firstname}', lastname = '{lastname}', user_name = '{user_name}', login_type = '{login_type}'
                # WHERE user_id = {user_id}
                # """
                update_query = update_user_query.format(firstname=firstname,lastname=lastname,username=username,user_id=existing_user)
                affected_rows = self.db_manager.execute_query(update_query)  # <- Note the change here
                print(affected_rows)

                self.db_manager.execute_query(update_query)
                
            except Exception as e:
                # Handle the case where the update query fails
                print(f"Error updating user: {e}")
        else:
            self.create_user(username,firstname,lastname,login_type)




# # # Example usage:
# user_handler = UserManagementHandler()
# # # user_id = user_handler.create_user('vaishnavi.Avhad', 'Vaishnavi', 'Avhad', 'Google')
# # # user_id = user_handler.create_user('vaishnavi.avhad', 'vaishnavi', 'avhad', 'Google')

# # users_list = user_handler.get_users_list()
# # # user_details = user_handler.get_user_details(13)
# # user_handler.upsert_user(10,'chittrangan.rathod', 'chittranjannnnnnn', 'rathodddddd','google')
