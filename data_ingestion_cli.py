import os
import argparse
from tqdm import tqdm
import pandas as pd
import toml
import logging
from dynaconf import Dynaconf
from backend.core.handler import (
    graphdb_handler, generator_handler, embedding_handler
)
from backend.non_functional_block.data_pipeline.core.handler import (
    data_loader_handler, prompt_processor_handler,
    node_resolver_handler,
    prompt_factory_handler,
    relationaldb_handler,
    get_connector_handler
)
from backend.non_functional_block.data_pipeline.regulator.regulator_node_creator import RegulatorNodeCreator
from backend.non_functional_block.data_pipeline.regulator.regulator_edge_creator import RegulatorEdgeCreator
from backend.non_functional_block.data_pipeline.core.data_pull_manager import DataPullManager
from backend.non_functional_block.data_pipeline.document.document_statedb_manager import DocumentStatedbManager
from backend.non_functional_block.data_pipeline.document.document_dataprocessor import DocumentDataProcessor
logging.basicConfig(level=logging.INFO)

def parse_args():
    parser = argparse.ArgumentParser(description="Data Pipeline CLI")
    parser.add_argument("-c", "--config_file", type=str, required=True, help="Path to the config file")
    return parser.parse_args()

def pull_data(config_data_ingestion, connector):
    try:
        data_pull_manager = DataPullManager(config=config_data_ingestion)
        data_pull_manager.run(connector=connector)
        logging.info("Data pulling completed successfully.")
    except Exception as pull_data_error:
        logging.error(f"Error during data pulling: {pull_data_error}")

def get_files_metadata_to_process(connector):
    files_to_be_processed = connector.get_files_to_be_processed()
    metas_to_be_processed = connector.get_metadatas_to_be_processed(files_to_be_processed)
    # try:
    # files_to_be_processed = data_loader.scan_landing_destination(connector)
    # metadata_df.id = metadata_df.id.astype(str)
    # master_directions_dic = metadata_df.to_dict(orient="records")
    # metas_to_be_processed = [
    #     m for f in files_to_be_processed
    #     for m in master_directions_dic
    #     if m["id"] == os.path.splitext(os.path.basename(f))[0]
    # ]
    return files_to_be_processed, metas_to_be_processed
    # except Exception as metadata_processing_error:
    #     logging.error(f"Error while processing metadata: {metadata_processing_error}")
    #     return [], []

def ingest_pull_data(config_data_ingestion, connector):
    try:    
        app_platform_config = Dynaconf(settings_files=[config_data_ingestion["DATA_INGESTION"]["CONFIG_FILE"], config_data_ingestion["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        embedding_model = embedding_handler(config=app_platform_config)
        generator = generator_handler(config=app_platform_config)
        graph_db = graphdb_handler(config=app_platform_config)
        print("~~~~~~~~~~~~~~~~~~~",type(graph_db), flush=True)
        text_db = relationaldb_handler(config=config_data_ingestion)
        processor = DocumentDataProcessor(chunk_size=500, chunk_overlap=50, connector=connector)
        statedb_manager = DocumentStatedbManager(text_db=text_db, processor=processor, config_data_ingestion=config_data_ingestion, connector=connector)
        node_creator = RegulatorNodeCreator(textdb=text_db)
        edge_creator = RegulatorEdgeCreator(graph_db=graph_db)
        node_resolver = node_resolver_handler(config=config_data_ingestion, text_db=text_db)
        prompt_factory = prompt_factory_handler(config=config_data_ingestion)
        prompt_processor = prompt_processor_handler(config=config_data_ingestion, generator=generator, prompts=prompt_factory.get_prompts(), connector=connector)
        data_loader = data_loader_handler(config=config_data_ingestion,
                                          statedb_manager=statedb_manager,
                                          embedding_model=embedding_model,
                                          data_ingestion_config=config_data_ingestion,
                                          app_platform_config=app_platform_config,
                                          node_creator=node_creator,
                                          edge_creator=edge_creator,
                                          node_resolver=node_resolver, 
                                          prompt_processor=prompt_processor,connector=connector)
        metadata_df = connector.read_csv()
        files, metadata = get_files_metadata_to_process(connector=connector)
        print("123", files, metadata, flush=True)
        data_loader.run(files_to_be_processed=files, metas_to_be_processed=metadata)

        for file, metadata in tqdm(
                    zip(files, metadata),
                    total=len(files),
                    desc="Moving Processed Data landing_folder to destination_folder",
                    ):
            all_files = ["textdb_checkpoint_file.txt", "embedding_checkpoint.txt", "prompt_textdb_checkpoint_file.txt", "graph_checkpoint_file.txt"]
            doc_id = str(metadata["id"])
            is_processed_in_all = all(connector.is_doc_id_processed(doc_id=doc_id, checkpoint_file=file) for file in all_files)

            if is_processed_in_all:
                connector.move_file_to_destination_folder(file)
                # data_loader.move_to_data_folder(file_path=file, data_folder=data_loader.destination_folder)
        # logging.info("Data ingestion completed successfully.")
    except Exception as data_ingestion_error:
        logging.error(f"Error during data ingestion: {data_ingestion_error}")

if __name__ == "__main__":
    args = parse_args()
    try:
        config = toml.load(args.config_file)
        connector = get_connector_handler(config=config)
        pull_data(config_data_ingestion=config, connector=connector)
        ingest_pull_data(config_data_ingestion=config, connector=connector)
    except Exception as main_error:
        logging.error(f"Failed to run the data pipeline: {main_error}")
