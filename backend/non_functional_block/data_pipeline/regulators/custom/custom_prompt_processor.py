from backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_processor import RegulatorGenericPromptProcessor

class CustomPromptProcessor(RegulatorGenericPromptProcessor):
    def __init__(self, generator, prompts, connector) -> None:
        super().__init__(generator=generator, prompts=prompts, connector=connector)
