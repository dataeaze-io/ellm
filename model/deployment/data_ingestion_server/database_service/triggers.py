from sqlalchemy import event
from sqlmodel import Session

from .models import Action, AuditStep, Info, Page, Section, Span, Document, Task


def setup_triggers(engine):
    """Setup event listeners to act as triggers for updating the Info table"""

    # update the task table with the corresponding doc_ids
    @event.listens_for(Document, "after_insert")
    def update_task_doc_ids(mapper, connection, target):
        with Session(connection) as session:
            task = session.get(Task, target.task_id)
            if not task:
                task = Task(task_id = target.task_id)
                session.add(task)
            session.commit()

    @event.listens_for(Page, "after_insert")
    def update_page_count(mapper, connection, target):
        with Session(connection) as session:
            # Get or create Info record
            info = session.get(Info, target.doc_id)
            if not info:
                info = Info(doc_id=target.doc_id)
                session.add(info)
            info.pages += 1
            session.commit()

    @event.listens_for(Page, "after_delete")
    def decrease_page_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if info:
                info.pages -= 1
                session.commit()

    @event.listens_for(Section, "after_insert")
    def update_section_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if not info:
                info = Info(doc_id=target.doc_id)
                session.add(info)
            info.sections += 1
            session.commit()

    @event.listens_for(Section, "after_delete")
    def decrease_section_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if info:
                info.sections -= 1
                session.commit()

    @event.listens_for(Action, "after_insert")
    def update_action_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if not info:
                info = Info(doc_id=target.doc_id)
                session.add(info)
            info.actions += 1
            session.commit()

    @event.listens_for(Action, "after_delete")
    def decrease_action_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if info:
                info.actions -= 1
                session.commit()

    @event.listens_for(Span, "after_insert")
    def update_span_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if not info:
                info = Info(doc_id=target.doc_id)
                session.add(info)
            info.spans += 1
            session.commit()

    @event.listens_for(Span, "after_delete")
    def decrease_span_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if info:
                info.spans -= 1
                session.commit()

    @event.listens_for(AuditStep, "after_insert")
    def update_step_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if not info:
                info = Info(doc_id=target.doc_id)
                session.add(info)
            info.steps += 1
            session.commit()

    @event.listens_for(AuditStep, "after_delete")
    def decrease_step_count(mapper, connection, target):
        with Session(connection) as session:
            info = session.get(Info, target.doc_id)
            if info:
                info.steps -= 1
                session.commit()