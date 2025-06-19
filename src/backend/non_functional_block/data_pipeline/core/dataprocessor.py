from abc import ABC, abstractmethod
from typing import List

from langchain_core.documents import Document


class DzDocumentProcessor(ABC):

    def __init__(self) -> None:
        pass

    @abstractmethod
    def read_file_pages(self, file_path: str) -> List[Document]:
        pass

    @abstractmethod
    def parse_file_pages(self, pages: List[Document]) -> List[Document]:
        pass

    @abstractmethod
    def preprocess_text(self, text):
        pass


