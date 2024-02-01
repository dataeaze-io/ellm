import requests
import numpy as np
import faiss
import pickle
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv

load_dotenv()
huggingface_tgi_api = os.getenv('HUGGINGFACE_TGI_API_LINK')


class SQLQueryGenerator:
    def __init__(self, vector_store_path, schema_info_path):
        self.vector_store_path = vector_store_path
        self.schema_info_path = schema_info_path
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

        # Load vector store and relationships
        self.faiss_index, self.schema_info, self.relationships = self.load_vector_store_and_relationships()

    def load_vector_store_and_relationships(self):
        faiss_index = faiss.read_index(os.path.join(self.vector_store_path, 'schema_faiss.index'))

        with open(os.path.join(self.schema_info_path, 'schema_info.pkl'), 'rb') as f:
            schema_info = pickle.load(f)
        with open(os.path.join(self.schema_info_path, 'relationships.pkl'), 'rb') as f:
            relationships = pickle.load(f)

        return faiss_index, schema_info, relationships

    def retrieve_relevant_info(self, question):
        question_embedding = self.model.encode(question).astype('float32')
        D, I = self.faiss_index.search(np.array([question_embedding]), k=10)
        relevant_schema_elements = [self.schema_info[i] for i in I[0]]

        relevant_tables, relevant_columns, relevant_relationships = {}, [], []

        for element in relevant_schema_elements:
            table, column = element.split('.')
            if table not in relevant_tables:
                relevant_tables[table] = []
            relevant_tables[table].append(column)

        for rel in self.relationships:
            if rel['table'] in relevant_tables or rel['referred_table'] in relevant_tables:
                relevant_relationships.append(rel)
                relevant_columns.append(
                    f"{rel['table']}.{rel['column']} (FK -> {rel['referred_table']}.{rel['referred_column']})")

        return relevant_tables, relevant_columns, relevant_relationships

    # Generate the prompt for GPT-3 to produce the SQL query
    def generate_prompt(self, question, relevant_tables, relevant_columns, relevant_relationships):
        prompt1 = ""
        for table, columns in relevant_tables.items():
            prompt1 += f"Table '{table}' with columns {', '.join(columns)}\n"

        if relevant_relationships:
            prompt1 += "\nRelationships:\n"
            for rel in relevant_relationships:
                prompt1 += f"Table {rel['table']}.{rel['column']} is related to {rel['referred_table']}.{rel['referred_column']}\n  give only query as it is directly executed on database"

        prompt = (
            "Below are sql tables schemas paired with instruction that describes a task. "
            "Using valid SQLite, write a response that appropriately completes the request for the provided tables. "
            f"### Instruction: {question} "
            f"### Database: 'tata_insurance_data' "
            f"### Input: {prompt1}\n "
            f"### Response: "
        )
        return prompt

    def query_sql_with_openai(self, prompt):
        try:
            response = requests.post(

                huggingface_tgi_api,
                json={"inputs": prompt}
            )

            # Check if the request was successful
            if response.status_code == 200:
                # The API returns a JSON response, we parse it to get the actual prediction
                response_json = response.json()
                if response_json and isinstance(response_json, list):
                    generated_text = response_json[0]['generated_text']
                    return generated_text
                else:
                    return "Unexpected JSON structure received."
            else:
                # If the response status code is not 200, something went wrong
                return f"Request failed with status code {response.status_code}: {response.text}"
        except Exception as e:
            # Catch any other exceptions and print an error message
            return str(e)
