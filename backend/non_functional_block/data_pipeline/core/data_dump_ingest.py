import subprocess
import os
import pandas as pd
import io
from tqdm import tqdm
import time
from azure.storage.blob import BlobServiceClient
import tempfile
from dynaconf import Dynaconf

from backend.core.handler import vectordb_handler, embedding_handler, graphdb_handler, relationaldb_handler
from backend.non_functional_block.data_pipeline.core.handler import get_connector_handler


class DataDumpIngest():
    def __init__(self, config) -> None:
        self.config=config

    def create_index_vectordb(self):
        cfg = Dynaconf(settings_files=[self.config["DATA_INGESTION"]["CONFIG_FILE"],self.config["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        emb_model = embedding_handler(config=cfg)
        vector_db = vectordb_handler(config=cfg, embedding=emb_model, regulator_list=[self.config["REGULATOR"].lower()])
        connector = get_connector_handler(config=self.config)
        dataset = connector.get_embedding(self.config[self.config["DESTINATION_TYPE"]]["EMBEDDING_FOLDER"])
        vector_db.update_vectordb_using_embedidngs(regulator_name = self.config["REGULATOR"], dataset=dataset)




    def restore_postgresql(self):
        cfg = Dynaconf(settings_files=[self.config["DATA_INGESTION"]["CONFIG_FILE"],self.config["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        relationaldb_handler(config=cfg)
        # Load configuration from TOML file

        db_config = cfg['RDBMS']["TEXTDB"]
        db_name = db_config['DATABASE_NAME']
        db_user = db_config['USERNAME']
        db_host = db_config['HOST']
        db_port = db_config['PORT']
        db_password = cfg['RDBMS_PASSWORD']["TEXTDB_PASSWORD"]

        if self.config['DESTINATION_TYPE'] == 'AZURE':
            blob_connection_string = self.config[self.config["DESTINATION_TYPE"]]['CONNECTION_STRING']
            container_name = self.config[self.config["DESTINATION_TYPE"]]['DESTINATION_FOLDER_PATH']
            blob_name = self.config[self.config["DESTINATION_TYPE"]]['TEXTDB_BLOB_NAME']

            # Initialize the BlobServiceClient
            blob_service_client = BlobServiceClient.from_connection_string(blob_connection_string)
            blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
            blob_properties = blob_client.get_blob_properties()
            blob_size = blob_properties.size


            # Download the blob with a progress bar
            with tempfile.NamedTemporaryFile(suffix=".sql") as tmp_file:
                stream = blob_client.download_blob()
                with tqdm(total=blob_size, unit="B", unit_scale=True, desc=blob_name) as progress_bar:
                    for chunk in stream.chunks():
                        tmp_file.write(chunk)
                        tmp_file.flush()
                        temp_file_path = tmp_file.name
                        progress_bar.update(len(chunk))
                
                try:
                    subprocess.run(f"PGPASSWORD='{db_password}' psql -U {db_user} -h {db_host} -p {db_port} {db_name} < {temp_file_path}", shell=True, check=True)
                    print(f"PostgreSQL database restored from: {blob_name}")
                except subprocess.CalledProcessError as e:
                    print(f"Error during PostgreSQL restore: {e}")
            
        else:
            container_name = self.config[self.config["DESTINATION_TYPE"]]['DESTINATION_FOLDER_PATH']
            blob_name = self.config[self.config["DESTINATION_TYPE"]]['TEXTDB_BLOB_NAME']

            temp_file_path = os.path.join(container_name,blob_name)

            try:
                subprocess.run(f"PGPASSWORD='{db_password}' psql -U {db_user} -h {db_host} -p {db_port} {db_name} < {temp_file_path}", shell=True, check=True)
                print(f"PostgreSQL database restored from: {blob_name}")
            except subprocess.CalledProcessError as e:
                print(f"Error during PostgreSQL restore: {e}")


    def update_neo4j_from_csv(self):
        # Load configuration from TOML file
        cfg = Dynaconf(settings_files=[self.config["DATA_INGESTION"]["CONFIG_FILE"],self.config["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        graphdb = graphdb_handler(config=cfg)


        # Azure Blob Storage configuration
        if self.config['DESTINATION_TYPE'] == 'AZURE':
            blob_connection_string = self.config[self.config["DESTINATION_TYPE"]]['CONNECTION_STRING']
            container_name = self.config[self.config["DESTINATION_TYPE"]]['DESTINATION_FOLDER_PATH']
            blob_name = self.config[self.config["DESTINATION_TYPE"]]['GRAPHDB_BLOB_NAME']

            # Connect to Neo4j
            # driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_username, neo4j_pass))

            # Initialize the BlobServiceClient
            blob_service_client = BlobServiceClient.from_connection_string(blob_connection_string)

            # Download the CSV file from Azure Blob Storage to an in-memory buffer
            blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
            csv_data = blob_client.download_blob().readall()

            # Read data from CSV
            df = pd.read_csv(io.BytesIO(csv_data))
        else:
            destination_path = self.config[self.config["DESTINATION_TYPE"]]['DESTINATION_FOLDER_PATH']
            df_name = self.config[self.config["DESTINATION_TYPE"]]['GRAPHDB_BLOB_NAME']

            final_path = os.path.join(destination_path,df_name)

            df = pd.read_csv(final_path)

        # Process data and update Neo4j
        try:
            # with graphdb.session() as session:
                for index, row in tqdm(df.iterrows(), total=df.shape[0]):
                    print(index)
                    if pd.notnull(row['_id']):
                        if row['_labels'].lower() == ":subject":
                            query = f'MERGE (s{row["_labels"]} {{old_id: {int(row["_id"])}, subject:"{row["subject"]}"}})'
                            graphdb.run_query(query)
                        else:
                            properties = [
                                f"old_id: {int(row['_id'])}",
                                f'circular_number: "{row["circular_number"]}"',
                                f'date: "{row["date"]}"'
                            ]
                            if not pd.isnull(row['pdf_link']):
                                properties.append(f'pdf_link: "{row["pdf_link"]}"')
                            if not pd.isnull(row['subject']):
                                subject = row["subject"].replace('"','\\"')
                                properties.append(f'subject: "{subject}"')
                            if not pd.isnull(row['regulator']):
                                properties.append(f'regulator: "{row["regulator"]}"')
                            if not pd.isnull(row['norm_number']):
                                properties.append(f'norm_number: "{row["norm_number"]}"')
                            if not pd.isnull(row['Sender']):
                                properties.append(f'Sender: "{row["Sender"]}"')
                            if not pd.isnull(row['regulator_document_type']):
                                properties.append(f'regulator_document_type: "{str(row["regulator_document_type"])}"')
                            # if not pd.isnull(row['summary']):
                            #     properties.append(f'summary: "{row["summary"]}"')
                            if not pd.isnull(row['id']):
                                properties.append(f'id: "{str(row["id"])}"')
                            # if not pd.isnull(row['ActionRequired']):
                            #     action_required_str = f'ActionRequired: "{row["ActionRequired"]}"'
                            #     properties.append(action_required_str)
                            query = f"MERGE (n{row['_labels']} {{{', '.join(properties)}}})"
                            graphdb.run_query(query)

                    if row['_type'] == 'makes_changes_to' and not pd.isnull(row['_start']) and not pd.isnull(row['_end']):
                        start_id = int(row['_start'])
                        end_id = int(row['_end'])
                        try:
                            explanation_final = row['explanation_final']
                            if pd.notnull(row['explanation_final']):
                                query = (
                                    "MATCH (startNode {old_id: $start_id}), (endNode {old_id: $end_id}) "
                                    "MERGE (startNode)-[:makes_changes_to {explanation_final: $explanation_final}]->(endNode)"
                                )
                                parameters = {'start_id': start_id, 'end_id': end_id, 'explanation_final': explanation_final}
                            else:
                                query = (
                                    "MATCH (startNode {old_id: $start_id}), (endNode {old_id: $end_id}) "
                                    "MERGE (startNode)-[:makes_changes_to]->(endNode)"
                                )
                                parameters = {'start_id': start_id, 'end_id': end_id}
                        except Exception:
                            query = (
                                "MATCH (startNode {old_id: $start_id}), (endNode {old_id: $end_id}) "
                                "MERGE (startNode)-[:makes_changes_to]->(endNode)"
                            )
                            parameters = {'start_id': start_id, 'end_id': end_id}
                        graphdb.run_query(query, parameters)

                    elif row['_type'] == 'has_title' and not pd.isnull(row['_start']) and not pd.isnull(row['_end']):
                        start_id = int(row['_start'])
                        end_id = int(row['_end'])
                        query = (
                            "MATCH (startNode {old_id: $start_id}), (endNode {old_id: $end_id}) "
                            "MERGE (startNode)-[:has_title]->(endNode)"
                        )
                        parameters = {'start_id': start_id, 'end_id': end_id}
                        graphdb.run_query(query, parameters)

                    elif row['_type'] == 'refers_to' and not pd.isnull(row['_start']) and not pd.isnull(row['_end']):
                        start_id = int(row['_start'])
                        end_id = int(row['_end'])
                        query = (
                            "MATCH (startNode {old_id: $start_id}), (endNode {old_id: $end_id}) "
                            "MERGE (startNode)-[:refers_to {explanation: $explanation}]->(endNode)"
                        )
                        parameters = {'start_id': start_id, 'end_id': end_id, 'explanation': row['explanation']}
                        graphdb.run_query(query, parameters)

                time.sleep(2)
                graphdb.run_query('match (n) remove n.old_id')
                print(f"Neo4j data updated from CSV: {blob_name}")

        except Exception as e:
            print(f"Error during Neo4j update: {e}")

