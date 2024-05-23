"""Module for AI Agent command functionality."""

from typing import Mapping, Sequence
from flask import jsonify
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.core.command import DZCommand
# Assuming necessary imports for AI agent creation
from langchain_community.agent_toolkits import create_sql_agent
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase

from langchain.chains import create_sql_query_chain
            

class Sql(DZCommand):
    """Represent an SQL command class.

    This class inherits from DZCommand and provides
    functionality to invoke an AI agent with a SQL database.

    Attributes
    ----------
        None

    Methods
    -------
        run: Executes the SQL command.

    """

    def run(self: "Sql", **kwargs: Mapping) -> jsonify:
        """Execute the SQL command.

        Returns the AI agent's response in JSON format.

        Args:
        ----
            **kwargs (dict): Keyword arguments containing
            necessary data for the command execution.

        Returns:
        -------
            JSON response: A JSON formatted response containing the AI agent's response.

        """
        try:
            user_input = kwargs["user_input"]
            db_uri = kwargs.get("db_uri", "sqlite:////home/ubuntu/Downloads/SampleSalesDB.db")
            
            # Create SQL Database connection
            db = SQLDatabase.from_uri(db_uri)

            llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)

            # Create query chain
            chain = create_sql_query_chain(llm, db)
            user_input.pop(0)
            user_input=" ".join(user_input)
            # Generate query using the chain
            query_result = chain.invoke({"question": user_input})
            print(query_result)
            # Execute the generated query
            result = db.run(query_result)

            
            response = jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": result
                    },
                }
            )

            return response
        except Exception as e:
            return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": f"<p>An error occurred: {str(e)}</p>"
                    },
                }
            )

    def __init__(self: "Sql", *args: Sequence, **kwargs: Mapping) -> None:
        """Initialize a new instance of the Sql class.

        Args:
        ----
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
        -------
            None

        """
        super().__init__(*args, **kwargs)
