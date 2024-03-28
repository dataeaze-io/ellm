from abc import ABC, abstractmethod
from typing import List, Dict

from langchain_core.documents import Document

from backend.non_functional_block.data_pipeline.core.file_reader import \
    DzFileReader
from backend.non_functional_block.data_pipeline.core.text_parser import \
    DzTextParser


class DzDocumentProcessor(ABC):

    def __init__(self) -> None:
        pass

    @abstractmethod
    def read_file_pages(self, file_path: str) -> List[Document]:
        pass

    def parse_file_pages(pages: List[Document]) -> List[Document]:
        pass


class DzFileProcessor(ABC):

    def __init__(
        self, file_reader: DzFileReader, text_parser: DzTextParser
    ) -> List[Document]:
        pass

    @abstractmethod
    def process_file(self, file_path: str, metadata: Dict[str, str]) -> List[Document]:
        pass
