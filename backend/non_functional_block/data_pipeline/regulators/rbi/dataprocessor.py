import os
from typing import Dict, List

from langchain.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from backend.non_functional_block.data_pipeline.core.dataprocessor import \
    DzDocumentProcessor


class RecursivePDFProcessor(DzDocumentProcessor):

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def read_file_pages(self, file_path: str) -> List[Document]:
        if not os.path.exists(file_path):
            raise FileNotFoundError
        pdf_loader = PyPDFLoader(file_path)
        pages = pdf_loader.load_and_split()
        return pages

    def parse_file_pages(self, pages: List[Document]) -> List[Document]:
        chunks = self.text_splitter.split_documents(pages)
        return chunks
