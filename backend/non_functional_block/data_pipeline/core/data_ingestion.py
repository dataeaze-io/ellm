from backend.non_functional_block.data_pipeline.core.handler import (
    data_loader_handler, prompt_processor_handler,
    node_resolver_handler,
    prompt_factory_handler,
    relationaldb_handler,
    get_connector_handler
)
from backend.core.handler import (
    graphdb_handler, generator_handler, embedding_handler
)
from dynaconf import Dynaconf

from backend.non_functional_block.data_pipeline.regulator.regulator_node_creator import RegulatorNodeCreator
from backend.non_functional_block.data_pipeline.regulator.regulator_edge_creator import RegulatorEdgeCreator
from backend.non_functional_block.data_pipeline.core.data_pull_manager import DataPullManager
from backend.non_functional_block.data_pipeline.document.document_statedb_manager import DocumentStatedbManager
from backend.non_functional_block.data_pipeline.document.document_dataprocessor import DocumentDataProcessor

class DataIngestion:
    def __init__(self, config_data_ingestion) -> None:
        self.app_platform_config = Dynaconf(settings_files=[config_data_ingestion["DATA_INGESTION"]["CONFIG_FILE"], config_data_ingestion["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        self.connector = get_connector_handler(config=config_data_ingestion)
        self.embedding_model = embedding_handler(config=self.app_platform_config)
        self.generator = generator_handler(config=self.app_platform_config)
        self.graph_db = graphdb_handler(config=self.app_platform_config)
        self.text_db = relationaldb_handler(config=config_data_ingestion)
        self.processor = DocumentDataProcessor(chunk_size=500, chunk_overlap=50, connector=self.connector)
        self.statedb_manager = DocumentStatedbManager(text_db=self.text_db, processor=self.processor, config_data_ingestion=config_data_ingestion, connector=self.connector)
        self.node_creator = RegulatorNodeCreator(textdb=self.text_db)
        self.edge_creator = RegulatorEdgeCreator(graph_db=self.graph_db)
        self.node_resolver = node_resolver_handler(config=config_data_ingestion, text_db=self.text_db)
        self.prompt_factory = prompt_factory_handler(config=config_data_ingestion)
        self.prompt_processor = prompt_processor_handler(config=config_data_ingestion, generator=self.generator, prompts=self.prompt_factory.get_prompts(), connector=self.connector)
        self.data_loader = data_loader_handler(config=config_data_ingestion,
                                          statedb_manager=self.statedb_manager,
                                          embedding_model=self.embedding_model,
                                          data_ingestion_config=config_data_ingestion,
                                          app_platform_config=self.app_platform_config,
                                          node_creator=self.node_creator,
                                          edge_creator=self.edge_creator,
                                          node_resolver=self.node_resolver, 
                                          prompt_processor=self.prompt_processor,connector=self.connector)
