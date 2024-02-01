import re
import sqlite3
import pandas as pd
from flask import jsonify
from langchain.utilities import SQLDatabase
from .RAG_retrival import SQLQueryGenerator
import os
from dotenv import load_dotenv

load_dotenv()
VECTOR_STORE_PATH = os.getenv('VECTOR_STORE_PATH')

SCHEMA_INFO_PATH = VECTOR_STORE_PATH
sql_query_generator = SQLQueryGenerator(VECTOR_STORE_PATH, SCHEMA_INFO_PATH)


def extract_sql_queries(input_string):
    pattern = r'\bSELECT\b.+?;'
    queries = re.findall(pattern, input_string, flags=re.IGNORECASE | re.DOTALL)
    queries = [query.replace('\n', ' ') for query in queries]
    if len(queries) >= 1:
        return queries[0]
    else:
        return "select * from tata_insurance_data limit 5;"


class BIAssistant:
    def __init__(self, db_uri):
        self.db = SQLDatabase.from_uri(db_uri)

    def mode_plot(self, user_input):

        relevant_tables, relevant_columns, relevant_relationships = sql_query_generator.retrieve_relevant_info(
            user_input)
        print("\nRelevent table:\n", relevant_tables, flush=True)
        prompt = sql_query_generator.generate_prompt(user_input, relevant_tables, relevant_columns,
                                                     relevant_relationships)
        print("\nPrompt:\n", prompt, flush=True)
        # sql_querys = sql_query_generator.query_sql_with_openai(prompt)
        # print(f"\nGenerated Response: {sql_querys}\n",flush=True)
        # sql_querys = extract_sql_queries(sql_querys)
        # print(f"\nGenerated sql query: {sql_querys} \n",flush=True)

        conn = sqlite3.connect('tata.db')
        cursor = conn.cursor()
        # cursor.execute(str(sql_querys))
        cursor.execute("select pin from tata_insurance_data limit 1;")

        result_df = pd.DataFrame(cursor.fetchall(), columns=[desc[0] for desc in cursor.description])
        result_df = result_df.fillna("-")
        # print(result_df, flush=True)

        if result_df.empty and not result_df.index.any():
            column_names = list(result_df.columns)
            # Create a DataFrame with a single row filled with "-"
            no_data_df = pd.DataFrame(["-"] * len(column_names)).transpose()
            no_data_df.columns = column_names
            # Convert the column names and the "-" row to JSON
            json_data = no_data_df.to_json(orient='records')
            sql_querys = "select pin from tata_insurance_data limit 1;"
            cursor.close()
            conn.close()
            return json_data, sql_querys

        else:
            json_data = result_df.to_json(orient='records')
            sql_querys = "select pin from tata_insurance_data limit 1;"
            cursor.close()
            conn.close()
            return json_data, sql_querys

    def mode_insight(self, user_input, session, extract_sql_queries):
        # The implementation of your mode_insight function
        pass

    def mode_report(self, question_query):
        # The implementation of your mode_report function
        result_data = []

        conn = sqlite3.connect('tata.db')
        cursor = conn.cursor()
        # Iterate through each query
        for query in question_query:
            query_string = query['query_string']
            query_answer = query['query_answer']

            try:
                # Execute the query
                print("we are in try ", flush=True)
                cursor.execute(query_answer)
                print("executed ###########", flush=True)

                result_df = pd.DataFrame(cursor.fetchall(), columns=[desc[0] for desc in cursor.description])
                result_df = result_df.fillna("-")
                json_data = result_df.to_dict(orient='records')

                # Append result data with description
                result_data.append({"description": query_string, "data": json_data})
                print("This is result data", result_data, flush=True)

            except Exception as e:
                # Handle any exceptions here
                print(f"Error executing query: {query_string}. Error: {str(e)}")

        # Close cursor and connection
        cursor.close()
        conn.close()

        final_result = jsonify({"asstresponse": result_data,
                                "is_dataframe": True})
        return final_result
