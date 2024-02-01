from .LLMReportsHandler import LLMReportsHandler



class LLMReportsWrapper:
    def __init__(self, db_url):
        self.handler = LLMReportsHandler(db_url)

    def create_new_report(self, user_id, report_name, report_description, report_question_answer_pairs):
        return self.handler.create_new_report(user_id, report_name, report_description, report_question_answer_pairs)

    def upsert_report(self, report_id, report_question_answer_pairs):
        return self.handler.upsert_report(report_id, report_question_answer_pairs)

    def get_all_reports(self, user_id):
        return self.handler.get_all_reports(user_id)

    def get_queries_for_report(self, report_id):
        return self.handler.get_queries_for_report(report_id)

    def get_report_ids_by_name(self, report_name):
        return self.handler.get_report_ids_by_name(report_name)

    def get_report_quetions_and_queries(self, report_id):
        return self.handler.get_report_queries_and_answers(report_id)
