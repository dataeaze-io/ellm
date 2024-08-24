import contextlib
from typing import Mapping, Sequence
from flask import jsonify, request
from sqlalchemy import create_engine, inspect, text  # Add inspect import
import pandas as pd
import asyncio

from backend.core.command import DZCommand
from backend.core.database import CompliDataBase
from .llm_generator import SQLQueryGenerator_langgraph


class Sql(DZCommand):
    """Represent an SQL command class."""

    def run(self: "Sql", **kwargs: Mapping) -> jsonify:
        """
        Execute the SQL command.

        This method handles user input, extracts the database schema, generates an SQL query using a language model,
        executes the query, and returns the result as a JSON response.

        Parameters
        ----------
        **kwargs : Mapping
            Arbitrary keyword arguments containing configuration and user input.

        Returns
        -------
        jsonify
            A JSON response containing the generated SQL query and the query result.
        """
        try:
            # Handle user input from JSON request
            with contextlib.suppress(Exception):
                kwargs["user_input"] = request.json["user_input"]

            # Handle user input from framework
            user_input = kwargs.get("user_input", None)
            if user_input is None:
                raise ValueError("user_input is not provided")

            # Ensure user_input is a list
            if isinstance(user_input, str):
                user_input = user_input.split()

            config = kwargs["cfg"]
            db_type = config.RDBMS.DATA.RDBMS_NAME
            db_uri = f"{db_type}://{config.RDBMS.DATA.USERNAME}:{config.RDBMS_PASSWORD.DATA_PASSWORD}@{config.RDBMS.DATA.HOST}:{config.RDBMS.DATA.PORT}/{config.RDBMS.DATA.DATABASE_NAME}"
            print("DB URI :", db_uri)
            # Create SQL Database connection
            db = CompliDataBase(db_uri)
            inspector = db.get_inspector()

            # Extract schema with data types
            schema = db.get_schema(inspector)

            # Convert schema to SQL `CREATE TABLE` statements
            schema_str = ""
            for table_name, columns in schema.items():
                columns_str = ",\n    ".join([f"{col_name} {col_type}" for col_name, col_type in columns])
                schema_str += f"CREATE TABLE {table_name} (\n    {columns_str}\n);\n\n"

            print("Schema :", schema_str)

            # Initialize LLM generator with schema and description
            description = "Schema extracted from the database"
            llm_generator = SQLQueryGenerator_langgraph(schema=schema_str, description=description)

            # Update user input
            user_input.pop(0)
            user_question = " ".join(user_input)

            # Generate SQL query using LLM generator
            query_result = asyncio.run(llm_generator.generate_sql_query_langgraph(user_question))

            # Ensure the query is a valid executable string
            if not query_result:
                raise ValueError("Generated query is empty or invalid")

            # Execute the generated query and convert result to DataFrame
            with db.engine.connect() as conn:
                cursor = conn.execute(text(query_result))
                result_df = pd.DataFrame(cursor.fetchall(), columns=cursor.keys())
                result_df = result_df.fillna("-")

            if result_df.empty and not result_df.index.any():
                column_names = list(result_df.columns)
                # Create a DataFrame with a single row filled with "-"
                no_data_df = pd.DataFrame(["-"] * len(column_names)).transpose()
                no_data_df.columns = column_names
                # Convert the column names and the "-" row to JSON
                result_json = no_data_df.to_json(orient='records')
            else:
                result_json = result_df.to_json(orient='records')

            response = jsonify(
                {
                    "content_type": "DzGraphUiComponent",
                    "content": {
                        "sql_query": query_result,
                        "asstresponse": result_json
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

    def __init__(self: "Sql", rule: str, methods: list, *args: Sequence, **kwargs: Mapping) -> None:
        """
        Initialize a new instance of the Sql class.

        Parameters
        ----------
        rule : str
            The endpoint rule.
        methods : list
            The allowed HTTP methods.
        *args : Sequence
            Variable length argument list.
        **kwargs : Mapping
            Arbitrary keyword arguments.

        Returns
        -------
        None
        """
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
