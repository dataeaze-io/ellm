import argparse
import toml
import logging
from backend.non_functional_block.data_pipeline.core.data_ingestion import DataIngestion
from tqdm import tqdm
logging.basicConfig(level=logging.INFO)

def parse_args():
    parser = argparse.ArgumentParser(description="Data Pipeline CLI")
    parser.add_argument("-c", "--config_file", type=str, required=True, help="Path to the config file")
    parser.add_argument("-t", "--task", type=str, choices=["pull_data", "ingest_pull_data", "pull_and_ingest"], required=True, help="Task to perform")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    try:
        config = toml.load(args.config_file)
        data_ingest = DataIngestion(config_data_ingestion=config)
        circular_dict = config['REGULATOR_DOC_TYPE']
        regulator = config["REGULATOR"]
        for doc_type, link in tqdm(circular_dict.items(),desc="Scraping data", unit=regulator):
        
            if args.task == "pull_data":
                data_ingest.pull_data(doc_type=doc_type, link=link)
            elif args.task == "ingest_pull_data":
                data_ingest.ingest_pull_data()
            elif args.task == "pull_and_ingest":
                data_ingest.pull_data(doc_type=doc_type, link=link)
                data_ingest.ingest_pull_data()
    
    except Exception as main_error:
        logging.error(f"Failed to run the data pipeline: {main_error}")

