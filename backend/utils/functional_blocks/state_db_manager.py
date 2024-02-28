from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class DZStateDBManager:
    """
    Class for managing interactions with a state database using SQLAlchemy.

    This class provides methods to create a connection, execute queries, and close the connection to a state database.

    Attributes:
        db_url (str): The URL of the database.
        db_name (str): The name of the database.
        engine: The SQLAlchemy engine object.
        Session: The sessionmaker object for creating sessions.

    Methods:
        create_connection: Creates a connection to the database.
        execute_query: Executes a SQL query on the database.
        close: Closes the connection to the database.
    """
    def __init__(self, db_url, db_name):
        """
        Initializes the DZStateDBManager instance.

        Args:
            db_url (str): The URL of the database.
            db_name (str): The name of the database.
        """
        # Read configuration for database connection
        self.db_url = db_url
        self.db_name = db_name
        self.engine = None
        self.Session = None

    def create_connection(self):
        """
        Creates a connection to the database.
        """
        # SQLAlchemy engine creation
        try:
            self.engine = create_engine(self.db_url + '/' + self.db_name)
            # Create a Session class bound to our engine
            self.Session = sessionmaker(bind=self.engine)
        except Exception as e:
            print(f"Error creating connection: {e}")

    def execute_query(self, query):
        """
        Executes a SQL query on the database.

        Args:
            query (str): The SQL query to execute.

        Returns:
            Union[None, int, list]: The result of the query. If the query is an INSERT, UPDATE, or DELETE, returns the count of affected rows. If the query is a SELECT, returns a list of rows.
        """
        # Query execution
        try:
            if self.Session is None:
                self.create_connection()
            session = self.Session()
            result_set = session.execute(text(query))
            # Commit the changes for INSERT, UPDATE and DELETE queries
            if any(qtype in query.upper() for qtype in ["INSERT", "UPDATE", "DELETE"]):
                session.commit()  # Committing the transaction
                return result_set.rowcount  # Returning the count of affected rows
            elif "SELECT" in query.upper():  
                rows = result_set.fetchall()
                print('!!!!!!!!!!!!!!!', rows)
                return rows
        except Exception as e:
            print(f"Error executing query: {e}")
            if session:
                session.rollback()  # Rolling back the transaction in case of error
            return None
        finally:
            if session:
                session.close()


    def close(self):
        """
        Closes the connection to the database.
        """
        try:
            if self.engine:
                self.engine.dispose()
        except Exception as e:
            print(f"Error closing connection: {e}")