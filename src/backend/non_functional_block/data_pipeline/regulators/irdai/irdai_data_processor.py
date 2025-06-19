import re
from src.backend.non_functional_block.data_pipeline.document.document_dataprocessor import DocumentDataProcessor

class IrdaiDataProcessor(DocumentDataProcessor):

    def __init__(self, **kwargs) -> None:
        super().__init__(chunk_size = kwargs['chunk_size'], chunk_overlap = kwargs['chunk_overlap'], connector = kwargs['connector'])

    def preprocess_text(self, text):
        # cleaned_text = self._remove_devanagari_character(text)
        return text

    def _remove_devanagari_character(self, text):
        # Regular expression to match Devanagari characters in the range U+0900 to U+097F
        devanagari_pattern = r'[\u0900-\u097F]+'
        # Replace Devanagari characters with an empty string
        cleaned_text = re.sub(devanagari_pattern, '', text)
        return cleaned_text

