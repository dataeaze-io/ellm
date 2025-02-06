from typing import List
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from backend.non_functional_block.data_pipeline.core.dataprocessor import \
    DzDocumentProcessor


class PdfProcessor(DzDocumentProcessor):

    def __init__(self, chunk_size: int, chunk_overlap: int, connector) -> None:
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.connector = connector

    def read_file_pages(self, file_path: str) -> List[Document]:
        pages = self.connector.read_pdf_pages(file_path)
        return pages


    def parse_file_pages(self, pages: List[Document]) -> List[Document]:
        """
        Splits the pages of a PDF file into smaller text chunks and returns them as a list of Document objects.

        This method uses the RecursiveCharacterTextSplitter to split the provided list of Document objects
        (representing pages) into smaller text chunks for easier processing.

        Parameters
        ----------
        pages : List[Document]
            A list of Document objects representing the pages of a PDF file.

        Returns
        -------
        List[Document]
            A list of Document objects representing the smaller text chunks of the PDF file.
        """
        chunks = self.text_splitter.split_documents(pages)
        return chunks
    
    def read_pdf_as_binary(self, pdf_path: str):
        pdf_content = self.connector.get_pdf_as_binary(pdf_path)
        return pdf_content
    
    def preprocess_text(self, text):
        return text
