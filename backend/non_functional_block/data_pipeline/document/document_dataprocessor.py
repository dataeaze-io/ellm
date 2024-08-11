from typing import List

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from backend.non_functional_block.data_pipeline.core.dataprocessor import \
    DzDocumentProcessor


class DocumentDataProcessor(DzDocumentProcessor):
    """
    A document processor class for processing PDF files into smaller text chunks using a recursive character text splitter.

    This class extends the DzDocumentProcessor and is designed to read PDF files, split their contents into pages,
    and further split those pages into smaller text chunks for easier processing.

    Attributes
    ----------
    chunk_size : int
        The size of each text chunk after splitting.
    chunk_overlap : int
        The number of overlapping characters between consecutive text chunks.
    text_splitter : RecursiveCharacterTextSplitter
        An instance of RecursiveCharacterTextSplitter used to split documents into smaller chunks.

    Methods
    -------
    read_file_pages(file_path: str) -> List[Document]
        Reads the pages of a PDF file and returns them as a list of Document objects.
    parse_file_pages(pages: List[Document]) -> List[Document]
        Splits the pages of a PDF file into smaller text chunks and returns them as a list of Document objects.
    """

    def __init__(self, chunk_size: int, chunk_overlap: int, connector) -> None:
        """
        Initializes the RegulatorRecursivePDFProcessor with the provided chunk size and chunk overlap.

        Parameters
        ----------
        chunk_size : int
            The size of each text chunk after splitting.
        chunk_overlap : int
            The number of overlapping characters between consecutive text chunks.
        """
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.connector = connector

    def read_file_pages(self, file_path: str) -> List[Document]:
        """
        Reads the pages of a PDF file and returns them as a list of Document objects.

        This method checks if the provided file path exists, loads the PDF file,
        and returns its contents as a list of Document objects representing each page.

        Parameters
        ----------
        file_path : str
            The path to the PDF file to be read.

        Returns
        -------
        List[Document]
            A list of Document objects representing the pages of the PDF file.

        Raises
        ------
        FileNotFoundError
            If the specified file does not exist.
        """
        pages = self.connector.read_pdf_pages(file_path)
        # if not os.path.exists(file_path):
        #     raise FileNotFoundError
        # pdf_loader = PyPDFLoader(file_path)
        # pages = pdf_loader.load()
        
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
        # with open(pdf_path, "rb") as file:
        #     pdf_content = file.read()
        return pdf_content
