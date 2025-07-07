from tqdm import tqdm
from datasets import Dataset
import concurrent.futures
import os
import logging 

from backend.non_functional_block.data_pipeline.core.dataloader import \
    DzDataLoader

from backend.utils.tracer import trace

class DocumentDataLoader(DzDataLoader):
    def __init__(
        self,
        embedding_model,
        data_ingestion_config,
        app_platform_config,
        statedb_manager,
        connector,
        vector_db
    ) -> None:
        self.landing_folder = str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']+'/'+data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['PDF_FOLDER_NAME'])
        self.destination_folder = str(data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['DESTINATION_FOLDER_PATH']+'/'+data_ingestion_config[data_ingestion_config['DESTINATION_TYPE']]['PROCESSED_PDF_FOLDER'])
        self.data_ingestion_config = data_ingestion_config
        self.app_platform_config = app_platform_config
        self.embedding_model = embedding_model
        self.statedb_manager = statedb_manager
        self.connector = connector
        self.vector_db = vector_db
        connector.initialize_checkpoint_file("textdb_checkpoint_file.txt")
        connector.initialize_checkpoint_file("embedding_checkpoint.txt")

    @trace
    def run(self, files_to_be_processed, metas_to_be_processed, custom_regulator_name=None, modify_textdb=False, file_info = None):
        for file, metadata in tqdm(
                    zip(files_to_be_processed, metas_to_be_processed),
                    total=len(files_to_be_processed),
                    desc="Ingesting Data in textDB and embedding",
                ):
            logging.info(f"Inserting data into textdb for document {file}")
            if os.path.splitext(os.path.basename(file))[0] == metadata["id"]:
                # ingest only in text db if saas deployment is detected
                if self.data_ingestion_config["DISABLE_QA_REF_CHANGES"]:
                    logging.info("Skipping vectorDB updation as qa and ref changes are disabled")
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

    #@trace
    def __update_textdb(self, file ,metadata, regulator, file_info=None):
        if self.statedb_manager.check_file_ingested(doc_id=metadata['id']):
            #self.statedb_manager.update_pipeline_run_details("text_db")
            return
        self.statedb_manager.insert_data(file ,metadata, regulator, file_info)

    #@trace
    def __update_vectordb(self, doc_id, regulator):
        if self.connector.is_doc_id_processed(str(doc_id), "embedding_checkpoint.txt"):
            #self.statedb_manager.update_pipeline_run_details("vector_db")
            print(f"Document ID {str(doc_id)} has already been processed for vectordb. Skipping.")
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
                        raise Exception(f"Failed during concurrent processing: {e}")

                    chunk_dataset = Dataset.from_dict(results)
                    # if not self.vector_db.check_index_exists(index_name=f"{regulator}_index"):
                    #     self.vector_db.create_index(index_name=f"{regulator}_index")
                    self.vector_db.update_vectordb_using_embedidngs(regulator_name=regulator,dataset=chunk_dataset)
                    self.connector.mark_doc_id_as_processed(str(doc_id), "embedding_checkpoint.txt")
                except Exception as e:
                    print("Error While ingesting data in vectordb ",e, flush=True)
