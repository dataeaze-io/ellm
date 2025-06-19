import argparse
import toml
import logging
import pkgutil
from src.backend.non_functional_block.data_pipeline.core.data_ingestion import DataIngestion
from src.backend.non_functional_block.data_pipeline.core.data_dump_ingest import DataDumpIngest
from tqdm import tqdm
logging.basicConfig(level=logging.INFO)

def parse_args():
    parser = argparse.ArgumentParser(description="Data Pipeline CLI")
    parser.add_argument("-c", "--config_file", type=str, required=True, help="Path to the config file")
    parser.add_argument("-t", "--task", type=str, choices=["pull_data", "ingest_pull_data", "pull_and_ingest", "ingest_dump_data", "update_textdb", "validate_completeness"], required=True, help="Task to perform")
    parser.add_argument("-d", "--databases", type=str, nargs="+" ,choices=["text","vector","graph"],required=False, help="Database to ingest")
    parser.add_argument("--doc-type", type=str, nargs="+" ,choices=["circulars", "master_circulars","master_directions"], required=False, help="Document type to ingest")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    header_b = pkgutil.get_data('version','version.txt' )
    header_utf = header_b.decode('UTF-8', 'ignore')
    print(header_utf,flush=True)
    try:
        config = toml.load(args.config_file)
        data_ingest = DataIngestion(config_data_ingestion=config)
        data_dump = DataDumpIngest(config=config)
        circular_dict = config['REGULATOR_DOC_TYPE']
        regulator = config["REGULATOR"]
        for doc_type, link in tqdm(circular_dict.items(),desc="Processing documents", unit=regulator):
        
            if args.task == "pull_data":
                data_ingest.pull_data(doc_type=doc_type, link=link)
            elif args.task == "ingest_pull_data":
                data_ingest.ingest_pull_data()
            elif args.task == "pull_and_ingest":
                data_ingest.pull_data(doc_type=doc_type, link=link)
                data_ingest.ingest_pull_data()
            elif args.task == 'validate_completeness':
                data_ingest.validate_completeness()
            elif args.task == "ingest_dump_data":
                if args.databases:
                    for entry in args.databases:
                        print(entry)
                        if entry == "vector":
                            data_dump.create_index_vectordb()
                        elif entry == "text":
                            data_dump.restore_postgresql()
                        elif entry == "graph":
                            data_dump.update_neo4j_from_csv()
                else:
                    data_dump.update_neo4j_from_csv()
                    data_dump.restore_postgresql()
                    data_dump.create_index_vectordb()
            elif args.task == "update_textdb":
                if args.doc_type:
                    data_ingest.update_existing(doc_type=args.doc_type)
                else:
                    print("Please specify the document type to update")


    
    except Exception as main_error:
        logging.error(f"Failed to run the data pipeline: {main_error}")

