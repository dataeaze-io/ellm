from typing import Iterable, Optional

from sqlmodel import Session, SQLModel, create_engine, select

from database_service.core import Database
from database_service.models import Document, Page, Section, Task, Action, Span, AuditStep, Reference, Change, Info
from database_service.triggers import setup_triggers


class DataIngestionDatabase(Database):
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url, echo=True)
        tables = [
            Document.__table__,
            Page.__table__,
            Section.__table__,
            Action.__table__,
            Span.__table__,
            AuditStep.__table__,
            Reference.__table__,
            Change.__table__,
            Info.__table__,
            Task.__table__
        ]
        SQLModel.metadata.create_all(self.engine, tables = tables)
        setup_triggers(self.engine)

    def save_documents(self, documents: Iterable[Document]):
        with Session(self.engine) as session:
            for document in documents:
                session.add(document)
            session.commit()

    def get_documents(self, task_id: Optional[str]) -> Iterable[Document]:
        with Session(self.engine) as session:
            if task_id:
                statement = select(Document).where(Document.task_id == task_id)
            else:
                raise ValueError("task_id must be provided")
            results = session.exec(statement)
            return results.all()

    def save_sections(self, sections: Iterable[Section]):
        with Session(self.engine) as session:
            for section in sections:
                session.add(section)
            session.commit()

    def get_sections(self, doc_id: str, task_id: Optional[str]) -> Iterable[Section]:
        with Session(self.engine) as session:
            if task_id:
                statement = select(Section).where(Section.task_id == task_id)
            elif doc_id:
                statement = select(Section).where(Section.doc_id == doc_id)
            else:
                raise ValueError("Either task_id or doc_id must be provided")
            results = session.exec(statement)
            return results.all()

    def save_pages(self, pages: Iterable[Page]):
        with Session(self.engine) as session:
            for page in pages:
                session.add(page)
            session.commit()

    def get_pages(self, doc_id: str, task_id: Optional[str]) -> Iterable[Page]:
        with Session(self.engine) as session:
            if task_id:
                statement = select(Page).where(Page.task_id == task_id)
            elif doc_id:
                statement = select(Page).where(Page.doc_id == doc_id)
            else:
                raise ValueError("Either task_id or doc_id must be provided")
            results = session.exec(statement)
            return results.all()

    def log_time(self, task_id:str, time:int, field_name:str):
        with Session(self.engine) as session:
            if task_id:
                statement = select(Task).where(Task.task_id == task_id)
                task = session.exec(statement).first()
                if not task:
                    task = Task(task_id=task_id)
                    session.add(task)

            if field_name == "document_ingestion":
                task.document_ingestion_time = time
            elif field_name == "section_extraction":
                task.section_extraction_time = time
            elif field_name == "page_extraction":
                task.page_extraction_time = time
            elif field_name == "action_extraction":
                task.action_extraction_time = time
            elif field_name == "step_extraction":
                task.step_extraction_time = time
            elif field_name == "span_extraction":
                task.span_extraction_time = time
            elif field_name == "reference_extraction":
                task.reference_extraction_time = time
            elif field_name == "change_extraction":
                task.change_extraction_time = time

            session.commit()
