from app.core.state_db_manager import StateDBManager
from langchain.vectorstores import FAISS
from app.core.vector_creator import VectorCreator
from app.core.rag_manager import RAGManager
import os
from langchain.vectorstores import FAISS
from langchain import LLMChain
from langchain.prompts.prompt import PromptTemplate
from app.core.llm_generator import LLMGenerator
from app.config.prompt import Similarticket_action_items_Summary
import app.config.prompt as Prompt
import json

gen_llm = LLMGenerator()
state_db = StateDBManager('postgresql://postgres:Test123@localhost', 'statedb')
vc = VectorCreator()

summary_file_id_query = "select file_id from issue_summary_file where file_path='{issue_path}';"

insert_query = """INSERT INTO supporteaze_issue_details (issue_id, issue_title, issue_number, ticket_summary, ticket_key_terms, ticket_action, ticket_action_resolution, summary_vector, issue_url, user_id, user_name, state, assignee, created_at, updated_at, closed_at, issue_labels, issue_type, year, closed_month,issue_short_summary, issue_brief_summary, file_name) VALUES 
('{issue_id}', '{issue_title}', '{issue_number}', '{ticket_summary}', '{ticket_key_terms}', '{ticket_action}', '{ticket_action_resolution}', '{summary_vector}', '{issue_url}', '{user_id}', '{user_name}', '{state}', '{assignee}', {created_at}, {updated_at}, {closed_at}, '{issue_labels}', '{issue_type}', '{year}', '{closed_month}','{issue_short_summary}','{issue_brief_summary}', '{file_name}');"""

class SimilarJsonProcessor:

    def __init__(self, issue_summary_db, issue_timeline_db) -> None:
        if os.path.exists(issue_summary_db):
            self.summary_vector_db = FAISS.load_local(issue_summary_db, vc.emb_model)
        if os.path.exists(issue_timeline_db):
            self.timeline_vector_db = FAISS.load_local(issue_timeline_db, vc.emb_model)

    def format_value_for_sql(self,value, is_timestamp=False):
        if value is None or (is_timestamp and not value.strip()):
            return 'NULL'  
        else:
            value = str(value).replace("'", "''")
            if is_timestamp:
                return f"'{value}'"  
            return f"'{value}'"  
    
    def upload_json_similar_database(self, issue_list):
        for issue_path in issue_list:
            print(issue_path)
            file_name = issue_path.split('/')[-1]
            query = summary_file_id_query.format(issue_path=issue_path)
            file_id = state_db.execute_query(query)[0][0]
            summary = self.get_issue_summary(file_id)
            print(summary)
            details = self.get_issue_details(issue_path)
            print(details)
            query= insert_query.format(issue_id=details[0], issue_title=details[1], issue_number=details[3], ticket_summary=summary[0], ticket_key_terms=summary[3], 
                                       ticket_action=summary[4], ticket_action_resolution=summary[5], summary_vector=summary[6], issue_url=details[2], user_id=details[4], user_name=details[5], state=details[6], assignee=details[7], created_at=self.format_value_for_sql(details[8],is_timestamp=True), updated_at=self.format_value_for_sql(details[9],is_timestamp=True), closed_at=self.format_value_for_sql(details[10],is_timestamp=True), issue_labels=details[11], issue_type=details[12], year=details[13], closed_month=details[14], issue_short_summary=summary[2], issue_brief_summary=summary[1], file_name=file_name)
            state_db.execute_query(query)




    def get_issue_summary(self, file_id):
        context = ''
        chunks = RAGManager.retrieve_similar_chunks(Prompt.Similarticket_action_items_Summary_question,self.summary_vector_db, {"file_id":int(file_id)})
        for i,D in chunks:
            i = dict(i)
            context = context + i['page_content']
        Similarticket_action_summary = self.get_response(context,Prompt.Similarticket_action_items_Summary)
        Similarticket_action_summary = Similarticket_action_summary.replace("'", "''")

        context = ''
        chunks = RAGManager.retrieve_similar_chunks(Prompt.Similarticket_Prompt_Brief_Summary_question,self.summary_vector_db, {"file_id":int(file_id)})
        for i,D in chunks:
            i = dict(i)
            context = context + i['page_content']
        similarticket_Prompt_Brief = self.get_response(context,Prompt.Similarticket_Prompt_Brief_Summary)
        similarticket_Prompt_Brief = similarticket_Prompt_Brief.replace("'", "''")

        context = ''
        chunks = RAGManager.retrieve_similar_chunks(Prompt.Similarticket_Prompt_Short_Summary_question,self.summary_vector_db, {"file_id":int(file_id)})
        for i,D in chunks:
            i = dict(i)
            context = context + i['page_content']
        Similarticket_Prompt_Short = self.get_response(context,Prompt.Similarticket_Prompt_Short_Summary)
        Similarticket_Prompt_Short = Similarticket_Prompt_Short.replace("'", "''")

        context = ''
        chunks = RAGManager.retrieve_similar_chunks(Prompt.Summary_KeyTerms_identification_question,self.summary_vector_db, {"file_id":int(file_id)})
        for i,D in chunks:
            i = dict(i)
            context = context + i['page_content']
        Summary_KeyTerms = self.get_response(context,Prompt.Summary_KeyTerms_identification)
        Summary_KeyTerms = Summary_KeyTerms.replace("'", "''")

        context = ''
        chunks = RAGManager.retrieve_similar_chunks(Prompt.Action_extraction_question,self.timeline_vector_db, {"file_id":int(file_id)})
        for i,D in chunks:
            i = dict(i)
            context = context + i['page_content']
        Action_extraction = self.get_response(context,Prompt.Action_extraction)
        Action_extraction = Action_extraction.replace("'", "''")

        context = ''
        chunks = RAGManager.retrieve_similar_chunks(Prompt.Action_resolution_extraction_question,self.timeline_vector_db, {"file_id":int(file_id)})
        for i,D in chunks:
            i = dict(i)
            context = context + i['page_content']
        Action_resolution_extraction = self.get_response(context,Prompt.Action_resolution_extraction)
        Action_resolution_extraction = Action_resolution_extraction.replace("'", "''")

        vector = list(VectorCreator.get_summary_embedding(Similarticket_action_summary+Summary_KeyTerms))



        return Similarticket_action_summary, similarticket_Prompt_Brief, Similarticket_Prompt_Short, Summary_KeyTerms, Action_extraction, Action_resolution_extraction, vector


        
    
    def get_response(self, context, prompt):
        response = RAGManager.generate_response_on_context(context, gen_llm, prompt)
        # llm = gen_llm.llm #LLMGenerator.initialise_generator()
        # llm_chain = LLMChain(llm=llm, prompt=PromptTemplate.from_template(prompt))  
        # response=llm_chain(inputs={"context": context})
        # return(response['text'])
        return response
    
    def get_issue_details(self, issue):
        with open(issue, 'r') as json_file:
            data = json.load(json_file)
            issue_id = data.get('id', '')
            
            issue_title = data.get('title', '')
            issue_url = data.get('html_url', '')
            issue_number = data.get('number', '')
            user_id = data['user']['id'] if 'user' in data and 'id' in data['user'] else ''
            user_name = data['user']['login'] if 'user' in data and 'login' in data['user'] else ''
            state = data.get('state', '')
            assignee = data['assignee']['login'] if data.get('assignee') and 'login' in data['assignee'] else ''
            created_at = data.get('created_at', '') or ''
            updated_at = data.get('updated_at', '') or ''
            closed_at = data.get('closed_at', '') or ''

            labels_str = ", ".join([label['name'] for label in data.get('labels', [])]) if 'labels' in data else ''
            issue_type = next((label['name'].split(":")[1].strip() for label in data['labels'] if label['name'].startswith("Type")), "not mentioned") if 'labels' in data else ''

            year = int(created_at[:4]) if created_at else 0
            closed_month = closed_at[:7] if closed_at else ''
            return issue_id, issue_title, issue_url, issue_number, user_id, user_name, state, assignee, created_at, updated_at, closed_at, labels_str, issue_type, year, closed_month
        
        




        
        


