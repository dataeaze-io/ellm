import hashlib
from datetime import datetime
from typing import Literal, Optional
from zoneinfo import ZoneInfo

import sqlmodel as sm
from sqlalchemy import Column, DateTime, PrimaryKeyConstraint, String


class Document(sm.SQLModel, table=True):
    __table_args__ = {"extend_existing": True}
    id: Optional[str] = sm.Field(
        default_factory=lambda: None,
        sa_column=Column(
            "id",
            String,
            primary_key=True,
            default=lambda context: hashlib.md5(
                context.get_current_parameters()["content"]
            ).hexdigest(),
        ),
    )
    task_id: str = sm.Field(foreign_key="task.task_id")
    name: str = sm.Field(default="")
    content: Optional[bytes] = None
    type_: str = Literal["pdf", "txt", "docx"]
    summary: str = sm.Field(default="")
    doc_name: str = sm.Field(default="")
    doc_identifier: str = sm.Field(default="")
    doc_date: Optional[datetime] = None
    created_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    modified_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        sa_column=Column(
            "modified_at",
            DateTime,
            onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        ),
    )


class Page(sm.SQLModel, table=True):
    __table_args__ = (PrimaryKeyConstraint("doc_id", "id"), {"extend_existing": True})
    id: int
    doc_id: str = sm.Field(foreign_key="document.id")
    text: str
    created_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    modified_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        sa_column=Column(
            "modified_at",
            DateTime,
            onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        ),
    )


class Section(sm.SQLModel, table=True):
    __table_args__ = (PrimaryKeyConstraint("doc_id", "id"), {"extend_existing": True})
    id: int
    name: str
    doc_id: str = sm.Field(foreign_key="document.id")
    text: str
    created_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    modified_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        sa_column=Column(
            "modified_at",
            DateTime,
            onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        ),
    )


class Action(sm.SQLModel, table=True):
    __table_args__ = (
        PrimaryKeyConstraint("doc_id", "section_id", "id"),
        {"extend_existing": True},
    )
    id: int
    section_id: str
    doc_id: str = sm.Field(foreign_key="document.id")
    name: str
    text: str
    created_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    modified_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        sa_column=Column(
            "modified_at",
            DateTime,
            onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        ),
    )


class Span(sm.SQLModel, table=True):
    __table_args__ = (
        PrimaryKeyConstraint("doc_id", "section_id", "action_id", "id"),
        {"extend_existing": True},
    )
    id: int
    action_id: int
    section_id: int
    doc_id: str = sm.Field(foreign_key="document.id")
    name: str
    text: str
    created_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    modified_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        sa_column=Column(
            "modified_at",
            DateTime,
            onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        ),
    )


class AuditStep(sm.SQLModel, table=True):
    __table_args__ = (
        PrimaryKeyConstraint("doc_id", "section_id", "action_id", "id"),
        {"extend_existing": True},
    )
    id: int
    action_id: int
    section_id: str
    doc_id: str = sm.Field(foreign_key="document.id")
    name: str
    text: str
    created_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    modified_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        sa_column=Column(
            "modified_at",
            DateTime,
            onupdate=lambda: datetime.now(ZoneInfo("Asia/Kolkata")),
        ),
    )


class Reference(sm.SQLModel, table=True):
    __table_args__ = (PrimaryKeyConstraint("doc_id", "id"), {"extend_existing": True})
    id: int
    doc_id: str = sm.Field(foreign_key="document.id")
    to: str = sm.Field(default="")
    context: str = sm.Field(default="")


class Change(sm.SQLModel, table=True):
    __table_args__ = (PrimaryKeyConstraint("doc_id", "id"), {"extend_existing": True})
    id: int
    doc_id: str = sm.Field(foreign_key="document.id")
    to: str = sm.Field(default="")
    context: str = sm.Field(default="")


class Info(sm.SQLModel, table=True):
    __table_args__ = (PrimaryKeyConstraint("doc_id"), {"extend_existing": True})
    doc_id: str = sm.Field(foreign_key="document.id")
    sections: int = sm.Field(default=0)
    pages: int = sm.Field(default=0)
    actions: int = sm.Field(default=0)
    steps: int = sm.Field(default=0)
    spans: int = sm.Field(default=0)


class Task(sm.SQLModel, table=True):
    task_id: str = sm.Field(default_factory=lambda: None, primary_key=True)
    started_at: datetime = sm.Field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Kolkata"))
    )
    # completed_at: datetime = sm.Field(default=None)
    completed_at: Optional[datetime] = sm.Field(default = None)
    document_ingestion_time: int = sm.Field(default=0)
    section_extraction_time: int = sm.Field(default=0)
    page_extraction_time: int = sm.Field(default=0)
    action_extraction_time: int = sm.Field(default=0)
    step_extraction_time: int = sm.Field(default=0)
    span_extraction_time: int = sm.Field(default=0)
    reference_extraction_time: int = sm.Field(default=0)
    change_extraction_time: int = sm.Field(default=0)
