from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_processor import RegulatorGenericPromptProcessor
# import json
# from src.backend.utils.tracer import trace_datapipeline

class IbbiPromptProcessor(RegulatorGenericPromptProcessor):
    def __init__(self,config, general_config, generator, prompts, connector, statedb_manager, text_db) -> None:
        super().__init__(config=config, general_config=general_config, generator=generator, prompts=prompts, connector=connector, statedb_manager=statedb_manager, text_db=text_db)
