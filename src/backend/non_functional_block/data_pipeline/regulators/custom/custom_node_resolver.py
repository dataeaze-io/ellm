
from src.backend.non_functional_block.data_pipeline.regulator.regulator_node_resolver import DocumentIdentifierNodeResolver


class CustomNodeResolver(DocumentIdentifierNodeResolver):

    def __init__(self, **kwargs) -> None:
        super().__init__(text_db=kwargs["text_db"])
        
