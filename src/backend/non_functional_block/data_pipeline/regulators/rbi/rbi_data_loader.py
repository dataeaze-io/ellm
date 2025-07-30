from src.backend.non_functional_block.data_pipeline.regulator.regulator_dataloader import RegulatorDataLoader

class RbiDataLoader(RegulatorDataLoader):

    def __init__(
        self,
        **kwargs        
    ) -> None:
        super().__init__(embedding_model=kwargs["embedding_model"],
                         data_ingestion_config=kwargs["data_ingestion_config"],
                         app_platform_config=kwargs["app_platform_config"],
                         statedb_manager=kwargs["statedb_manager"],
                         node_creator = kwargs["node_creator"],
                         node_resolver = kwargs["node_resolver"],
                         edge_creator = kwargs["edge_creator"],
                         prompt_processor = kwargs["prompt_processor"],
                         connector = kwargs["connector"],
                         vector_db=kwargs["vector_db"],
                         rate_limiter=kwargs["rate_limiter"]
                         )    
