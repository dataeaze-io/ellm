import re
from src.backend.non_functional_block.data_pipeline.document.document_dataprocessor import DocumentDataProcessor

class NfraDataProcessor(DocumentDataProcessor):

    def __init__(self, **kwargs) -> None:
        super().__init__(chunk_size = kwargs['chunk_size'], chunk_overlap = kwargs['chunk_overlap'], connector = kwargs['connector'])
