from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_processor import RegulatorGenericPromptProcessor

class CustomPromptProcessor(RegulatorGenericPromptProcessor):
    def __init__(self, config, generator, prompts, connector, statedb_manager) -> None:
        super().__init__(config=config, generator=generator, prompts=prompts, connector=connector, statedb_manager=statedb_manager)
