"""managing interactions with a state database."""
from __future__ import annotations

import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


class DZStateDBManager:
    """Class for managing interactions with a state database using SQLAlchemy.

    This class provides methods to create a connection,
    execute queries, and close the connection to a state database.

    Attributes
    ----------
        db_url (str): The URL of the database.
        db_name (str): The name of the database.
        engine: The SQLAlchemy engine object.
        Session: The sessionmaker object for creating sessions.

    Methods
    -------
        create_connection: Creates a connection to the database.
        execute_query: Executes a SQL query on the database.
        close: Closes the connection to the database.

    """

    def __init__(self: DZStateDBManager, db_url: str, db_name: str) -> None:
        """Initialize the DZStateDBManager instance.

        Args:
        ----
            db_url : str
                The URL of the database.
            db_name : str
                The name of the database.

        """
        # Read configuration for database connection
        self.db_url = db_url
        self.db_name = db_name
        self.engine = None
        self.Session = None

    def create_connection(self: DZStateDBManager) -> None:
        """Create a connection to the database.

        Returns
        -------
            None

        """
        # SQLAlchemy engine creation
        try:
            self.engine = create_engine(self.db_url + "/" + self.db_name)
            self.Session = sessionmaker(bind=self.engine)
        except KeyError:
            logging.exception("Error creating connection")

    # def execute_query(self: DZStateDBManager, query: str) -> int | list[tuple] | None:
    #     """Execute a SQL query on the database.

    #     Args:
    #     ----
    #         query : str
    #             The SQL query to execute.

    #     Returns:
    #     -------
    #         Optional[int | list[tuple]]:
    #         The result of the query. If the query is an INSERT, UPDATE,
    #         or DELETE, return the count of affected rows. If the query
    #         is a SELECT, return a list of rows.

    #     """
    #     try:
    #         if self.Session is None:
    #             self.create_connection()
    #         session = self.Session()
    #         result_set = session.execute(text(query))
    #         if any(qtype in query.upper() for qtype in ["INSERT", "UPDATE", "DELETE"]):
    #             session.commit()
    #             return result_set.rowcount
    #         if "SELECT" in query.upper():
    #             return result_set.fetchall()
    #     except KeyError:
    #         if session:
    #             session.rollback()
    #         logging.exception("Error executing query")
    #     finally:
    #         if session:
                # session.close()
            
    def execute_query(
        self: "DZStateDBManager",
        query: str,
        params: tuple = None  # Added params with default value
    ) -> int | list[tuple] | None:
        """Execute a SQL query on the database.

        Args:
        ----
            query : str
                The SQL query to execute.
            params : tuple, optional
                The parameters to pass to the SQL query.

        Returns:
        -------
            Optional[int | list[tuple]]:
                The result of the query. If the query is an INSERT, UPDATE,
                or DELETE, return the count of affected rows. If the query
                is a SELECT, return a list of rows.
        """
        session = None
        try:
            if self.Session is None:
                self.create_connection()
            session = self.Session()
            if params:
                result_set = session.execute(text(query), params)
            else:
                result_set = session.execute(text(query))
            
            if any(qtype in query.upper() for qtype in ["INSERT", "UPDATE", "DELETE"]):
                session.commit()
                return result_set.rowcount
            if "SELECT" in query.upper():
                return result_set.fetchall()
        except KeyError:
            if session:
                session.rollback()
            logging.exception("Error executing query")
        except Exception as e:
            if session:
                session.rollback()
            logging.exception(f"Unexpected error: {e}")
        finally:
            if session:
                session.close()


    def close(self: DZStateDBManager) -> None:
        """Close the connection to the database.

        Returns
        -------
            None

        """
        try:
            if self.engine:
                self.engine.dispose()
        except KeyError:
            logging.exception("Error closing connection")
