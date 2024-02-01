from sqlalchemy import create_engine, inspect
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import pickle
import os
from dotenv import load_dotenv

load_dotenv()
DB_URI_TO_EXECUTE_QUERY = os.getenv('DB_URI')
VECTOR_STORE_PATH = os.getenv('VECTOR_STORE_PATH')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL')

# Set up the database connection
DATABASE_URI = DB_URI_TO_EXECUTE_QUERY
engine = create_engine(DATABASE_URI)
inspector = inspect(engine)

# Load the text embedding model
model = SentenceTransformer(EMBEDDING_MODEL)

# Collect information about the database schema
schema_info = []
relationships = []


def funtion_to_create_vectore_store():
    for table_name in inspector.get_table_names():
        columns = inspector.get_columns(table_name)
        foreign_keys = inspector.get_foreign_keys(table_name)
        for column in columns:
            schema_info.append(f"{table_name}.{column['name']}")
        for fk in foreign_keys:
            # ForeignKeyConstraint object does not exist in SQLite.
            # The following code assumes that the schema conforms with other SQL backends supported by SQLAlchemy.
            # If using SQLite or another backend that has different ForeignKey handling,
            # this part must be adjusted accordingly.
            fk_name = fk['name']
            source_column = fk['constrained_columns'][0]  # Assuming there's only one column in the list
            referred_table = fk['referred_table']
            referred_column = fk['referred_columns'][0]  # Again, assuming there's only one column
            relationships.append({
                'table': table_name,
                'column': source_column,
                'foreign_key_name': fk_name,
                'referred_table': referred_table,
                'referred_column': referred_column
            })

    print(schema_info)
    print(relationships)

    # Encode the information into vector embeddings
    schema_embeddings = model.encode(schema_info)
    embedding_size = schema_embeddings.shape[1]
    schema_embeddings = np.array(schema_embeddings, dtype='float32')

    # Create the FAISS index for the schema
    schema_index = faiss.IndexFlatL2(embedding_size)
    schema_index.add(schema_embeddings)

    # Save the index and the schema_info mapping
    vector_store_path = VECTOR_STORE_PATH
    os.makedirs(vector_store_path, exist_ok=True)

    # Saving the FAISS index for the schema
    faiss.write_index(schema_index, os.path.join(vector_store_path, 'schema_faiss.index'))

    # Saving the schema info
    with open(os.path.join(vector_store_path, 'schema_info.pkl'), 'wb') as f:
        pickle.dump(schema_info, f)

    # Optional: Saving relationships
    with open(os.path.join(vector_store_path, 'relationships.pkl'), 'wb') as f:
        pickle.dump(relationships, f)

    print(f"FAISS index, schema info, and relationships saved to {vector_store_path}")
