from sqlalchemy import create_engine, Column, String, ForeignKey, Text, Boolean, DateTime
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.sql import func
from sqlalchemy import Integer

Base = declarative_base()


class AssistantReport(Base):
    __tablename__ = 'assistant_reports_table'

    report_id = Column(Integer, primary_key=True, autoincrement=True)
    report_name = Column(String, nullable=False)
    report_description = Column(String)
    owner_user_id = Column(String, nullable=False)
    is_sql_query_report_flag = Column(Boolean, default=False)
    creation_date = Column(DateTime(timezone=True), server_default=func.now())
    last_update_ts = Column(DateTime(timezone=True), onupdate=func.now())


class AssistantReportQuery(Base):
    __tablename__ = 'assistant_report_queries_table'

    query_id = Column(Integer, primary_key=True, autoincrement=True)
    report_id = Column(Integer, ForeignKey('assistant_reports_table.report_id'))
    query_string = Column(Text)
    query_answer = Column(Text)
    query_sequence_number = Column(Integer)
    is_sql_query_flag = Column(Boolean, default=False)
    display_order_sequence_number = Column(Integer)
    creation_date = Column(DateTime(timezone=True), server_default=func.now())
    last_update_ts = Column(DateTime(timezone=True), onupdate=func.now())


class LLMReportsHandler:
    def __init__(self, db_url):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def create_new_report(self, user_id, report_name, report_description, report_question_answer_pairs):
        new_report = AssistantReport(
            report_name=report_name,
            report_description=report_description,
            owner_user_id=user_id
        )
        self.session.add(new_report)
        self.session.commit()

        for sequence_number, (query, answer) in enumerate(report_question_answer_pairs, 1):
            new_query = AssistantReportQuery(
                report_id=new_report.report_id,
                query_string=query,
                query_answer=str(answer),
                query_sequence_number=sequence_number
            )
            self.session.add(new_query)

        self.session.commit()
        return new_report.report_id

    def upsert_report(self, report_id, report_question_answer_pairs):
        # Implement logic to update existing report with new set of questions
        pass

    def get_all_reports(self, user_id):
        reports = self.session.query(AssistantReport).filter_by(owner_user_id=str(user_id)).all()

        return {report.report_name: report.report_id for report in reports}

    def get_queries_for_report(self, report_id):
        queries = self.session.query(AssistantReportQuery).filter_by(report_id=report_id).all()
        return [query.query_string for query in queries]

    def get_report_ids_by_name(self, report_name):
        report_ids = self.session.query(AssistantReport.report_id).filter_by(report_name=report_name).all()
        return [report_id[0] for report_id in report_ids]

    def get_report_queries_and_answers(self, report_id):
        queries = self.session.query(AssistantReportQuery).filter_by(report_id=report_id).all()
        result_data = []
        for query in queries:
            result_data.append({
                'query_string': query.query_string,
                'query_answer': query.query_answer
            })
        return result_data
