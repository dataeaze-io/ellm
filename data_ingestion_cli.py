import argparse
from tqdm import tqdm
import toml
import logging
from backend.non_functional_block.data_pipeline.core.data_pull_manager import DataPullManager
from backend.non_functional_block.data_pipeline.core.data_ingestion import DataIngestion
logging.basicConfig(level=logging.INFO)

def parse_args():
    parser = argparse.ArgumentParser(description="Data Pipeline CLI")
    parser.add_argument("-c", "--config_file", type=str, required=True, help="Path to the config file")
    return parser.parse_args()

def pull_data(config_data_ingestion, data_ingestion):
    try:
        data_pull_manager = DataPullManager(config=config_data_ingestion)
        c=data_ingestion.connector
        data_pull_manager.run(connector=c)
        logging.info("Data pulling completed successfully.")
    except Exception as pull_data_error:
        logging.error(f"Error during data pulling: {pull_data_error}")

def get_files_metadata_to_process(connector):
    files_to_be_processed = connector.get_files_to_be_processed()
    files, metas_to_be_processed = connector.get_metadatas_to_be_processed(files_to_be_processed)
    return files, metas_to_be_processed

def ingest_pull_data(data_ingestion):
    try:    
        files, metadata = get_files_metadata_to_process(connector=data_ingestion.connector)
        data_ingestion.data_loader.run(files_to_be_processed=files, metas_to_be_processed=metadata)

        for file, metadata in tqdm(
                    zip(files, metadata),
                    total=len(files),
                    desc="Moving Processed Data landing_folder to destination_folder",
                    ):
            all_files = ["textdb_checkpoint_file.txt", "embedding_checkpoint.txt", "prompt_textdb_checkpoint_file.txt", "graph_checkpoint_file.txt"]
            doc_id = str(metadata["id"])
            is_processed_in_all = all(data_ingestion.connector.is_doc_id_processed(doc_id=doc_id, checkpoint_file=file) for file in all_files)

            if is_processed_in_all:
                data_ingestion.connector.move_file_to_destination_folder(file)
                data_ingestion.data_loader.move_to_data_folder(file_path=file, data_folder=data_ingestion.data_loader.destination_folder)
        logging.info("Data ingestion completed successfully.")
    except Exception as data_ingestion_error:
        logging.error(f"Error during data ingestion: {data_ingestion_error}")

if __name__ == "__main__":
    args = parse_args()
    try:
        config = toml.load(args.config_file)
        data_ingest  = DataIngestion(config_data_ingestion=config)
        pull_data(config_data_ingestion=config, data_ingestion=data_ingest)
        ingest_pull_data(data_ingestion=data_ingest)
    except Exception as main_error:
        logging.error(f"Failed to run the data pipeline: {main_error}")

