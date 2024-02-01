from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, MetaData, Table, ForeignKey
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import DeclarativeMeta

Base: DeclarativeMeta = declarative_base()

class MasterUser(Base):
    __tablename__ = 'master_user'

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    registration_date = Column(DateTime, server_default=func.now(), nullable=False)

class AssistantQueriesAudit(Base):
    __tablename__ = 'assistant_queries_audit'

    query_entry_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('master_user.user_id'), nullable=False)
    query_question = Column(String, nullable=False)
    is_answer_returned = Column(Boolean, nullable=False)
    answer_returned = Column(String)
    creation_ts = Column(DateTime, server_default=func.now(), nullable=False)
    user_feedback_incorrect_flag = Column(Boolean, default=False)
    user_feedback_irrelevant = Column(Boolean, default=False)

class LLMQuestionsAuditHandler:
    def __init__(self, db_url):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def add_record_to_master(self, email, name, registration_date):
        existing_user = self.session.query(MasterUser).filter_by(email=email).first()

        if existing_user:
            return existing_user.user_id, email

        new_user = MasterUser(email=email, name=name, registration_date=registration_date)
        self.session.add(new_user)
        self.session.commit()
        return new_user.user_id, email

    def add_audit_record(self, user_id, query_question, is_answer_returned, answer_returned):
        new_query = AssistantQueriesAudit(
            user_id=user_id,
            query_question=query_question,
            is_answer_returned=is_answer_returned,
            answer_returned=answer_returned
        )
        self.session.add(new_query)
        self.session.commit()
        return new_query.query_entry_id

    def upsert_audit_feedback_entry(self, query_entry_id, user_feedback_incorrect, user_feedback_irrelevent):
        query = self.session.query(AssistantQueriesAudit).filter_by(query_entry_id=query_entry_id).first()
        if query:
            query.user_feedback_incorrect_flag = user_feedback_incorrect
            query.user_feedback_irrelevant = user_feedback_irrelevent
            self.session.commit()
            return query.query_entry_id

    def get_audit_records(self, user_id):
        return self.session.query(AssistantQueriesAudit.query_question).filter_by(user_id=user_id).all()

    def get_audit_records_with_query(self, user_id, questions):
        query = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.user_id == user_id,
            AssistantQueriesAudit.query_question.in_(questions)
        ).all()
        return query

    def get_audit_summary_userlevel(self, user_id, start_time, end_time):
        total_queries = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.user_id == user_id,
            AssistantQueriesAudit.creation_ts >= start_time,
            AssistantQueriesAudit.creation_ts <= end_time
        ).count()

        incorrect_count = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.user_id == user_id,
            AssistantQueriesAudit.creation_ts >= start_time,
            AssistantQueriesAudit.creation_ts <= end_time,
            AssistantQueriesAudit.user_feedback_incorrect_flag.is_(True)
        ).count()

        irrelevant_count = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.user_id == user_id,
            AssistantQueriesAudit.creation_ts >= start_time,
            AssistantQueriesAudit.creation_ts <= end_time,
            AssistantQueriesAudit.user_feedback_irrelevant.is_(True)
        ).count()

        incorrect_percentage = (incorrect_count / total_queries) * 100 if total_queries > 0 else 0
        irrelevant_percentage = (irrelevant_count / total_queries) * 100 if total_queries > 0 else 0

        return {
            'total_queries': total_queries,
            'queries_per_user_average': total_queries,
            'incorrect_percentage': incorrect_percentage,
            'irrelevant_percentage': irrelevant_percentage
        }

    def get_audit_summary_allusers(self, start_time, end_time):
        unique_users_count = self.session.query(AssistantQueriesAudit.user_id).distinct().count()

        total_queries_all = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.creation_ts >= start_time,
            AssistantQueriesAudit.creation_ts <= end_time
        ).count()

        incorrect_count_all = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.creation_ts >= start_time,
            AssistantQueriesAudit.creation_ts <= end_time,
            AssistantQueriesAudit.user_feedback_incorrect_flag.is_(True)
        ).count()

        irrelevant_count_all = self.session.query(AssistantQueriesAudit).filter(
            AssistantQueriesAudit.creation_ts >= start_time,
            AssistantQueriesAudit.creation_ts <= end_time,
            AssistantQueriesAudit.user_feedback_irrelevant.is_(True)
        ).count()

        incorrect_percentage_all = (incorrect_count_all / total_queries_all) * 100 if total_queries_all > 0 else 0
        irrelevant_percentage_all = (irrelevant_count_all / total_queries_all) * 100 if total_queries_all > 0 else 0

        return {
            'unique_users_count': unique_users_count,
            'total_queries_all': total_queries_all,
            'queries_per_user_average_all': total_queries_all / unique_users_count if unique_users_count > 0 else 0,
            'incorrect_percentage_all': incorrect_percentage_all,
            'irrelevant_percentage_all': irrelevant_percentage_all
        }

    def __del__(self):
        self.session.close()

