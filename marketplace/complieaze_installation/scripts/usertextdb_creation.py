from dynaconf import Dynaconf
from sqlalchemy import create_engine, text
import psycopg2
import toml
import subprocess
import os

# Paths to configuration files
config_file = '/home/azureuser/config.toml'
azure_config_file = '/home/azureuser/config/azure_config.toml'
secret_config_file = '/home/azureuser/config/.secrets.toml'
sql_file_path = '/home/azureuser/scripts/usertextdb.sql'  # Path to the SQL file

# Load configurations using Dynaconf
fg = Dynaconf(settings_files=[config_file, azure_config_file, secret_config_file])

# Extract parameters from Dynaconf
db_user = fg["RDBMS"]["TEXTDB"]["USERNAME"]
db_password = fg["RDBMS_PASSWORD"]["USER_PASSWORD"]
db_host = fg["RDBMS"]["TEXTDB"]["HOST"]
db_port = 5432  # Default PostgreSQL port
database_name = 'user_textdb'

# Load the email list from the configuration
email_id_1 = fg['email_id']  # Email from config.toml
email_id_list = fg['SUPER_ADMIN_EMAIL']  # List of emails from azure_config.toml


db_params = {
    'dbname': database_name,  # replace with your database name
    'user': db_user,        # replace with your PostgreSQL username
    'password': db_password,  # replace with your PostgreSQL password
    'host': db_host,  # replace with your host
    'port': db_port  # default PostgreSQL port
}


def check_if_email_exists(email, engine):
    """Check if the email already exists in the cfg_users table."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 FROM public.cfg_users WHERE user_name = :email LIMIT 1"), {"email": email}).fetchone()
            return result is not None
    except Exception as e:
        print(f"Error checking email existence for {email}: {e}")
        return False

def insert_user_data(email, engine):
    """Insert user data into the tables if the email does not exist."""
    print(email)
    if check_if_email_exists(email, engine):
        print(f"Email {email} already exists. Skipping insertion.")
        return

    try:
        with engine.connect() as conn:
            # Insert into cfg_users
            conn.execute(text(f"""INSERT INTO public.cfg_users (user_name, firstname, lastname, invitation_status)
            VALUES ('{email}', '-', '-', 'Pending');"""))
            conn.execute(text(f"""INSERT INTO public.acl_rule (username, role, regulator)
            VALUES ('{email}', '{{Super Admin}}', '{{Full Access}}');"""))

            print(f"Successfully inserted data for {email}.")
    except Exception as e:
        print(f"Error inserting data for {email}: {e}")


def create_database():
    """Create the database if it doesn't exist and load the SQL file into it."""
    try:
        # Connect to the default database to create the target database
        conn = psycopg2.connect(
            dbname="postgres", user=db_user, password=db_password, host=db_host, port=db_port
        )
        conn.autocommit = True
        cur = conn.cursor()

        # Check if the database exists
        cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{database_name}'")
        exists = cur.fetchone()

        if not exists:
            # If the database does not exist, create it
            print(f"Database {database_name} does not exist. Creating it...")
            cur.execute(f"CREATE DATABASE {database_name}")
            print(f"Database {database_name} created successfully.")
        else:
            print(f"Database {database_name} already exists.")

        # Close the initial connection
        cur.close()
        conn.close()

    except Exception as e:
        print(f"Error creating database: {e}")
        
def execute_sql_file_using_psql(file_path, db_params):
    """Execute the SQL file to populate the database."""
    try:
        # Construct the psql command to ingest the SQL file
        command = [
            'psql',
            '-h', db_params['host'],
            '-U', db_params['user'],
            '-d', db_params['dbname'],
            '-p', str(db_params['port']),
            '-f', file_path
        ]

        # Set the password environment variable for the psql command
        env = os.environ.copy()
        env['PGPASSWORD'] = db_params['password']

        # Run the psql command using subprocess
        subprocess.run(command, check=True, env=env)

        print("SQL file ingested successfully.")

    except subprocess.CalledProcessError as e:
        print(f"Error executing the SQL file with psql: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")

# Main execution
if __name__ == "__main__":
    try:
        # Create the database if it doesn't exist
        create_database()
        
        # Now connect to the actual database for ingestion
        engine = create_engine(
            f'postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{database_name}', isolation_level="AUTOCOMMIT"
        )

        # Execute the SQL file to populate the database
        execute_sql_file_using_psql(sql_file_path, db_params)

        # Insert data for the first email from config.toml
        insert_user_data(email_id_1, engine)

        # Insert data for each email in the list from azure_config.toml
        for email in email_id_list:
            insert_user_data(email, engine)

    except Exception as main_exception:
        print(f"Error: {main_exception}")
