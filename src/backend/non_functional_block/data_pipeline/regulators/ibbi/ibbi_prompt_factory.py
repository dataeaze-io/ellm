from src.backend.non_functional_block.data_pipeline.regulator.regulator_generic_prompt_factory import RegulatorPromptFactory

class IbbiPromptFactory(RegulatorPromptFactory):
    def __init__(self) -> None:
        super().__init__()
