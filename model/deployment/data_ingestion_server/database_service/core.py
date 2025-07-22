from abc import ABC, abstractmethod
from typing import Iterable 
from database_service.models import Section, Page, Document

class Database(ABC):

    @abstractmethod
    def save_documents(self, documents: Iterable[Document]) -> None:
        pass
    @abstractmethod
    def save_sections(self, sections: Iterable[Section]) -> None:
        pass

    @abstractmethod
    def get_sections(self, doc_id: str) -> Iterable[Section]:
        pass

    @abstractmethod
    def save_pages(self, pages: Iterable[Page]) -> None:
        pass

    @abstractmethod
    def get_pages(self, doc_id: str) -> Iterable[Page]:
        pass