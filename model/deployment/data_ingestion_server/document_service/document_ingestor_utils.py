import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional, Union

import magic
import pytz
from sqlmodel import Session 

from database_service.core import Database
from database_service.models import Document, Task
from document_service.core import DocumentIngestorInterface
from logger_service.core import Logger


class DocumentIngestorService(DocumentIngestorInterface):
    def __init__(self, database: Database, logger: Logger):
        self.database = database
        self.logger = logger

    def ingest_documents(
        self, file_paths: Iterable[Union[Path, str]], task_id: Optional[str] = None
    ) -> str:
        """
        Ingest documents into the database.
        """
        docs = []
        mime = magic.Magic(mime=True)

        # Use provided task_id or generate a new one
        if task_id is None:
            task_id = datetime.now(pytz.timezone("Asia/Kolkata")).strftime(
                "%Y%m%d%H%M%S"
            )

        # Create a Task record for timing
        with Session(self.database.engine) as session:
            task = Task(task_id=task_id)
            session.add(task)
            session.commit()
            self.logger.info(f"Created Task record with ID: {task_id}")

        for file_path in file_paths:
            if isinstance(file_path, str):
                file_path = Path(file_path)
            if not file_path.exists():
                self.logger.error(f"File not found: {file_path} for task {task_id}")
                sys.exit(1)

            # Read the file content
            with open(file_path, "rb") as f:
                content = f.read()
                file_type = mime.from_buffer(content)

            document = Document(
                task_id=task_id,
                name=file_path.name,
                content=content,
                type_=file_type,
            )
            docs.append(document)
        self.logger.info(
            f"Starting ingestion of {len(docs)} documents with taskid {task_id}"
        )
        self.database.save_documents(documents=docs)
        self.logger.info(
            f"Completed ingestion of {len(docs)} documents with taskid {task_id} completed"
        )
        return task_id