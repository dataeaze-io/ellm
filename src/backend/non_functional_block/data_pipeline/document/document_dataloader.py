from tqdm import tqdm
from datasets import Dataset
import concurrent.futures
import os

from src.backend.non_functional_block.data_pipeline.core.dataloader import \
    DzDataLoader

from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger




class DocumentDataLoader(DzDataLoader):
    def __init__(
        self,
        embedding_model,
        data_ingestion_config,
        app_platform_config,
        statedb_manager,
        connector,
        vector_db,
        rate_limiter
    ) -> None:
        self.landing_folder = os.path.join(
            str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']),
            str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['PDF_FOLDER_NAME'])
        )
        self.destination_folder = os.path.join(
            str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']),
            str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['PROCESSED_PDF_FOLDER'])
        )
        self.doc_folder_path = os.path.join(
            str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']),
            str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DOC_FOLDER_NAME'])
        )

        self.data_ingestion_config = data_ingestion_config
        self.app_platform_config = app_platform_config
        self.embedding_model = embedding_model
        self.statedb_manager = statedb_manager
        self.connector = connector
        self.vector_db = vector_db
        self.rate_limiter = rate_limiter
        connector.initialize_checkpoint_file("textdb_checkpoint_file.txt")
        connector.initialize_checkpoint_file("embedding_checkpoint.txt")

    @trace_datapipeline(phase="data_ingestion")
    def run(self, files_to_be_processed, metas_to_be_processed, custom_regulator_name=None, modify_textdb=False, file_info = None):
        logger.bind(phase="data_ingestion").info("In Document Data Loader run method")
        for file, metadata in tqdm(
                    zip(files_to_be_processed, metas_to_be_processed),
                    total=len(files_to_be_processed),
                    desc="Ingesting Data in textDB and embedding",
                ):
            if os.path.splitext(os.path.basename(file))[0] == metadata["id"]:
                if self.data_ingestion_config["DISABLE_VECTOR_DB"]:
                    logger.bind(phase="data_ingestion").info("Skipping vectorDB updation for SAAS deployment")
                    self.__update_textdb(file ,metadata, self.data_ingestion_config["REGULATOR"])
                    continue
                if modify_textdb:
                    continue
                if self.data_ingestion_config["CUSTOM_REGULATOR"].strip().lower() == "true":
                    self.__update_textdb(file ,metadata, custom_regulator_name, file_info)  ## this method inserts into text_db not update
                    self.__update_vectordb(doc_id = metadata["id"], regulator=custom_regulator_name)## this method inserts into vector_db not update
                else:
                    if self.data_ingestion_config["INGEST_ONLY_TEXTDB"].strip().lower() == "true":
                        self.__update_textdb(file ,metadata, self.data_ingestion_config["REGULATOR"])
                    else:
                        self.__update_textdb(file ,metadata, self.data_ingestion_config["REGULATOR"])
                        self.__update_vectordb(doc_id = metadata["id"], regulator=self.data_ingestion_config["REGULATOR"])

    @trace_datapipeline(phase="data_ingestion")
    def __update_textdb(self, file ,metadata, regulator, file_info=None):

        try:
            if self.statedb_manager.check_file_ingested(doc_id=metadata['id']):
                return
            if self.check_doc_file(file_path=file):
                if self.convert_doc_to_pdf(file_path=file, doc_folder_path=self.doc_folder_path):
                    file = file.replace('.docx', '.pdf').replace('.doc', '.pdf')
                    logger.bind(phase="data_ingestion").info("Converted %s to PDF", file)
                else:
                    logger.bind(phase="data_ingestion").error("Failed to convert %s to PDF", file)
                    return

            self.statedb_manager.insert_data(file ,metadata, regulator, file_info)
            logger.bind(phase="data_ingestion").info("File %s ingested successfully", file)
        except Exception as e:
            logger.bind(phase="data_ingestion").error("Error while updating textdb: %s", str(e))
            raise

    @trace_datapipeline(phase="data_ingestion")
    def __update_vectordb(self, doc_id, regulator):
        if self.connector.is_doc_id_processed(str(doc_id), "embedding_checkpoint.txt"):
            logger.bind(phase="data_ingestion").info(f"Document ID {str(doc_id)} has already been processed for vectordb. Skipping.")
        else:
            regulator = regulator.lower()
            query_template ="""
                                SELECT d.id, d.text FROM doctext d
                                JOIN docmeta m 
                                ON d.id = m.id 
                                WHERE m.meta->>'doc_type' = 'chunk' and m.id LIKE '{doc_id}%' 
                            """
            query = query_template.format(doc_id=doc_id)
            chunk_data=self.statedb_manager.text_db.execute_query(query)
            if len(chunk_data) > 0:
                try:
                    def process_item(item):
                        """Process a single item to get the embedding."""
                        try:
                            emb = self.embedding_model.get_embeddings(item["text"])
                            return item["id"], item["text"], emb
                        except Exception as e:
                            logger.bind(phase="data_ingestion").error(f"Error processing item {item['id']}: {e}")
                            raise Exception(f"Failed to process item with id {item['id']}: {e}")

                    results = {"id": [], "text": [], "embedding": []}

                    try:
                        with concurrent.futures.ThreadPoolExecutor() as executor:
                            future_to_item = {executor.submit(process_item, item): item for item in chunk_data}
                            for future in concurrent.futures.as_completed(future_to_item):
                                item_id, item_text, item_emb = future.result()
                                results["id"].append(item_id)
                                results["text"].append(item_text)
                                results["embedding"].append(item_emb)
                    except Exception as e:
                        logger.bind(phase="data_ingestion").error(f"Error during concurrent processing: {e}")
                        raise Exception(f"Failed during concurrent processing: {e}")

                    chunk_dataset = Dataset.from_dict(results)
                    if not self.vector_db.check_index_exists(index_name=f"{regulator}_index"):
                        self.vector_db.create_index(index_name=f"{regulator}_index")
                    self.vector_db.update_vectordb_using_embedidngs(regulator_name=regulator,dataset=chunk_dataset)
                    self.statedb_manager.text_db.update_reg_metadata(id=doc_id, is_invectordb=True)
                    self.connector.mark_doc_id_as_processed(str(doc_id), "embedding_checkpoint.txt")
                    logger.bind(phase="data_ingestion").info(f"Document ID {str(doc_id)} successfully ingested into vectordb.")
                except Exception as e:
                    logger.bind(phase="data_ingestion").error(f"Error while ingesting data in vectordb: {e}")