from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
# import app.config.config as cfg

class DZStateDBManager:
    def __init__(self, db_url, db_name):
        # Read configuration for database connection
        self.db_url = db_url
        self.db_name = db_name
        self.engine = None
        self.Session = None

    def create_connection(self):
        # SQLAlchemy engine creation
        try:
            self.engine = create_engine(self.db_url + '/' + self.db_name)
            # Create a Session class bound to our engine
            self.Session = sessionmaker(bind=self.engine)
        except Exception as e:
            print(f"Error creating connection: {e}")

    def execute_query(self, query):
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
        # Connection close
        try:
            if self.engine:
                self.engine.dispose()
        except Exception as e:
            print(f"Error closing connection: {e}")