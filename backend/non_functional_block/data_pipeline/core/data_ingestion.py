from backend.non_functional_block.data_pipeline.core.handler import (
    data_loader_handler, prompt_processor_handler,
    node_resolver_handler,
    prompt_factory_handler,
    get_connector_handler,
    get_data_processor_handler
)
from backend.core.handler import (
    graphdb_handler, generator_handler, embedding_handler, vectordb_handler,relationaldb_handler
)
from dynaconf import Dynaconf
from tqdm import tqdm
import logging
from datetime import datetime
from backend.non_functional_block.data_pipeline.regulator.regulator_node_creator import RegulatorNodeCreator
from backend.non_functional_block.data_pipeline.regulator.regulator_edge_creator import RegulatorEdgeCreator
from backend.non_functional_block.data_pipeline.document.document_statedb_manager import DocumentStatedbManager
# from backend.non_functional_block.data_pipeline.document.document_dataprocessor import DocumentDataProcessor
from backend.non_functional_block.data_pipeline.core.data_pull_manager import DataPullManager
from concurrent.futures import ThreadPoolExecutor, as_completed

class DataIngestion:
    def __init__(self, config_data_ingestion) -> None:
        self.config_data_ingestion=config_data_ingestion
        self.app_platform_config = Dynaconf(settings_files=[config_data_ingestion["DATA_INGESTION"]["CONFIG_FILE"], config_data_ingestion["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        self.connector = get_connector_handler(config=config_data_ingestion)
        self.embedding_model = embedding_handler(config=self.app_platform_config)
        self.graph_db = graphdb_handler(config=self.app_platform_config)
        self.text_db = relationaldb_handler(config=self.app_platform_config)
        self.generator = generator_handler(config=self.app_platform_config, text_db=self.text_db)
        self.vector_db = vectordb_handler(config=self.app_platform_config, embedding=self.embedding_model,regulator_list=[self.config_data_ingestion["REGULATOR"].lower()])
        self.processor = get_data_processor_handler(config=self.config_data_ingestion, chunk_size=self.config_data_ingestion['CHUNK_SIZE'], chunk_overlap=self.config_data_ingestion['CHUNK_OVERLAP'], connector=self.connector)
        self.statedb_manager = DocumentStatedbManager(text_db=self.text_db, processor=self.processor, config_data_ingestion=config_data_ingestion, connector=self.connector)
        self.node_creator = RegulatorNodeCreator(textdb=self.text_db)
        self.edge_creator = RegulatorEdgeCreator(graph_db=self.graph_db)
        self.node_resolver = node_resolver_handler(config=config_data_ingestion, text_db=self.text_db)
        self.prompt_factory = prompt_factory_handler(config=config_data_ingestion)
        self.prompt_processor = prompt_processor_handler(config=config_data_ingestion, generator=self.generator, prompts=self.prompt_factory.get_prompts(), connector=self.connector, statedb_manager=self.statedb_manager)
        self.data_loader = data_loader_handler(config=config_data_ingestion,
                                          statedb_manager=self.statedb_manager,
                                          embedding_model=self.embedding_model,
                                          data_ingestion_config=config_data_ingestion,
                                          app_platform_config=self.app_platform_config,
                                          node_creator=self.node_creator,
                                          edge_creator=self.edge_creator,
                                          node_resolver=self.node_resolver,
                                          prompt_processor=self.prompt_processor,connector=self.connector,vector_db=self.vector_db)
    
    def pull_data(self, doc_type, link):
        try:
            data_pull_manager = DataPullManager(config=self.config_data_ingestion, textdb=self.text_db, doc_type=doc_type, link=link)
            c=self.connector
            data_pull_manager.run(connector=c)
            logging.info("Data pulling completed successfully.")
        except Exception as pull_data_error:
            logging.error(f"Error during data pulling: {pull_data_error}")

    def __get_files_metadata_to_process(self):
        files_to_be_processed = self.connector.get_files_to_be_processed()
        files, metas_to_be_processed = self.connector.get_metadatas_to_be_processed(files_to_be_processed)
        return files, metas_to_be_processed

    def ingest_pull_data(self):
        try:    
            ingestion_script_id = str(datetime.now())
            files, metadatas = self.__get_files_metadata_to_process()
            self.data_loader.run(files_to_be_processed=files, metas_to_be_processed=metadatas)

            for file, metadata in tqdm(
                        zip(files, metadatas),
                        total=len(files),
                        desc="Moving Processed Data landing_folder to destination_folder",
                        ):
                all_files = ["embedding_checkpoint.txt", "prompt_textdb_checkpoint_file.txt", "graph_checkpoint_file.txt"]
                doc_id = str(metadata["id"])
                is_processed_in_all = all(self.connector.is_doc_id_processed(doc_id=doc_id, checkpoint_file=file) for file in all_files)

                if is_processed_in_all:
                    file = file.replace('.docx', '.pdf').replace('.doc', '.pdf')
                    self.connector.move_file_to_destination_folder(file)
                    # self.data_loader.move_to_data_folder(file_path=file, data_folder=self.data_loader.destination_folder)
            
            ids_from_metadata = [i['id'] for i in metadatas]
            text_ingestion_logs = self.text_db.check_ingestion_health(ids_checkpoint_path=ids_from_metadata)
            ids_for_graph = [i['id'] for i in metadatas if i['regulator_document_type'] == 'circulars']
            graph_ingestion_logs = self.graph_db.check_graphdb_health(id_list=ids_for_graph)
            all_chunks = []
                
            for doc_id in ids_from_metadata:
                chunk_query = f"select * from doctext where id like '{doc_id}-%-%-%';"
                get_chunks = [i['id'] for i in self.text_db.execute_query(chunk_query)]
                all_chunks.extend(get_chunks)
            vector_ingestion_logs = self.vector_db.check_id_exists(ids_list=all_chunks,regulator_name=self.config_data_ingestion["REGULATOR"])   

            self.text_db.ingest_logs(
                ingest_id = ingestion_script_id, 
                metadatas = metadatas, 
                text_db_logs = text_ingestion_logs, 
                graph_db_logs = graph_ingestion_logs, 
                vector_db_logs = vector_ingestion_logs,
                regulator = self.config_data_ingestion["REGULATOR"]
                )

            logging.info("Data ingestion completed successfully.")
        except Exception as data_ingestion_error:
            logging.error(f"Error during data ingestion: {data_ingestion_error}")
            
    
    def update_existing(self, doc_type):
        regulator = self.config_data_ingestion["REGULATOR"].lower()
        doc_type = tuple(doc_type)
        print(doc_type, regulator)
        query = """select id, 
        meta->>'subject' as subject, 
        meta->>'norm_number' as circular_number, 
        meta->>'regulator_document_type' as regulator_document_type 
        from docmeta 
        where meta->>'regulator_document_type' in :doc_type 
        and regulator in (:regulator) 
        order by 
        CASE 
        WHEN length(meta->>'date') = 4 THEN to_date(meta->>'date', 'YYYY')
        WHEN length(meta->>'date') = 10 THEN to_date(meta->>'date', 'DD-MM-YYYY') 
        ELSE NULL 
        END DESC;"""
        
        params = {'doc_type':doc_type, 'regulator':regulator}
        metadatas = self.text_db.execute_query(query = query, params=params)
        # query = "select id, meta->>'subject' as subject, meta->>'norm_number' as circular_number, meta->>'regulator_document_type' as regulator_document_type from docmeta where id = 'cab280a541fdb9d5b6699af6e189b1b3835aa3d330b51e434bfd2d3dd8d5cfa7';"
        # metadatas = self.text_db.execute_query(query = query)
        def fetch_and_save_pdf(doc_id):
            data_query = "select * from docdata where id = :doc_id;"
            params = {'doc_id': doc_id}
            data = self.text_db.execute_query(query=data_query, params=params)

            if data:  # If PDF data is retrieved
                pdf_save_location = self.config_data_ingestion[self.config_data_ingestion["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"]+ "/"+self.config_data_ingestion[self.config_data_ingestion["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]+"/"+ f"{doc_id}.pdf"
                self.connector.save_pdf(data[0]['content'], pdf_save_location)
                return f"Saved PDF for ID {doc_id} at {pdf_save_location}"
            return f"No PDF data found for ID {doc_id}"
        with ThreadPoolExecutor() as executor:
            futures = {executor.submit(fetch_and_save_pdf, entry['id']): entry['id'] for entry in metadatas}
            for future in as_completed(futures):
                print(future.result())


        files_to_be_processed = self.connector.get_files_to_be_processed()
        files, metadatas = self.connector.get_metadatas_to_be_processed(files_to_be_processed, metadatas)
        self.data_loader.run(files_to_be_processed=files, metas_to_be_processed=metadatas, modify_textdb=True)




