from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable, Optional, Union

from database_service.models import Document, Page, Section

class SectionExtractorInterface(ABC):
    """
    Extracts sections from a document.
    """

    @abstractmethod
    def extract_sections(
        self, pdf_paths: Iterable[Union[Path, str, Document]], task_id: Optional[str]
    ) -> Iterable[Section]:
        pass


class PageExtractorInterface(ABC):
    """
    Extracts pages from a document.
    """

    @abstractmethod
    def extract_pages(
        self, pdf_paths: Iterable[Union[Path, str, Document]], task_id: Optional[str]
    ) -> Iterable[Page]:
        pass


class DocumentIngestorInterface(ABC):
    """
    Ingest documents into the database.
    """

    @abstractmethod
    def ingest_documents(
        self, file_paths: Iterable[Union[Path, str]], task_id: Optional[str] = None
    ) -> str:
        pass
