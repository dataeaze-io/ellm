from pathlib import Path
from typing import Iterable, Union, Dict 

from fastapi import UploadFile

from database_service.core import Database
from document_service.core import DocumentIngestorInterface, SectionExtractorInterface
from logger_service.core import Logger
from workflow_service.core import WorkflowInterface
from timer_service.timer import LocalTimer


class WorkflowService(WorkflowInterface):
    def __init__(
        self,
        database: Database,
        document_ingestor: DocumentIngestorInterface,
        section_extractor: SectionExtractorInterface,
        loggers: Dict[str, Logger]
    ):
        self.database = database
        self.document_ingestor = document_ingestor
        self.section_extractor = section_extractor
        self.loggers = loggers
        self.timer = LocalTimer()

    def execute(self, file_paths: Iterable[Union[Path, str, UploadFile]]):
        with self.timer:
            task_id = self.document_ingestor.ingest_documents(file_paths=file_paths, task_id=None)
        self.loggers["document_ingestion"].info(f"Document ingestion completed in {self.timer.avg_elapsed_ms()}")
        self.database.log_time(task_id, self.timer.avg_elapsed_ms(), "document_ingestion")
        with self.timer:
            sections = self.section_extractor.extract_sections(pdf_paths=[], task_id=task_id)
        self.loggers["section_extraction"].info(f"Document ingestion completed in {self.timer.avg_elapsed_ms()}")
        self.database.log_time(task_id, self.timer.avg_elapsed_ms(), "section_extraction")
        return {"task_id": task_id, "sections": sections}