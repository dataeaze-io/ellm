from typing import List
from pathlib import Path
from langchain_core.documents import Document

from backend.non_functional_block.data_pipeline.core.dataprocessor import \
    DzDocumentProcessor


class ExcelProcessor(DzDocumentProcessor):

    def __init__(self, connector) -> None:
        self.chunk_size = '500'
        self.connector = connector

    def read_file_pages(self, file_path: str, file_info=None) -> List[Document]:
        pages = self.connector.read_excel_pages(file_path, file_info)
        return pages


    def parse_file_pages(self, pages: List[Document]) -> List[Document]:
        chunks = pages
        return chunks
    
    def read_pdf_as_binary(self, pdf_path: str):
        pdf_content = self.connector.get_pdf_as_binary(pdf_path)
        return pdf_content
    
    def preprocess_text(self, text):
        return text
