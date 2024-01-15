
from app.core.state_db_manager import StateDBManager
from app.support_functional_blocks.issue_handler import IssueHandler
from app.functional_blocks.conversation_handler import ConversationHandler
from app.core.llm_generator import LLMGenerator
from app.non_functional_block.browse.browse_documents import BrowseDocuments
from app.functional_blocks.search_similar_handler import SearchSimilarHandler
from app.core.rag_manager import RAGManager
import app.config.prompt as prompt
import json
from flask import jsonify
gen_llm = LLMGenerator()

issue = IssueHandler('/home/user/LLM/dz/support_espressif_db')
br = BrowseDocuments()
state_db = StateDBManager('postgresql://postgres:pass@localhost', 'statedb')

file_name_query = """
            SELECT file_name from supporteaze_issue_details
            WHERE issue_id = '{issue_id}'
        """
ticket_info_query = "SELECT user_name,issue_url,created_at,state,closed_at,issue_title, issue_id FROM supporteaze_issue_details WHERE file_name = '{file_name}'"

ticket_short_brief_query = "SELECT issue_short_summary, issue_brief_summary FROM supporteaze_issue_details WHERE file_name = '{file_name}'"


similar_seach_query='''SELECT issue_id, issue_title, created_at, state, issue_url, ticket_summary, ticket_key_terms, ticket_action, ticket_action_resolution, supporteaze_issue_details.summary_vector <-> source_vector.summary_vector AS distance FROM supporteaze_issue_details, (SELECT summary_vector FROM supporteaze_issue_details WHERE file_name = '{file_name}' LIMIT 1) AS source_vector WHERE supporteaze_issue_details.file_name != '{file_name}' ORDER BY distance LIMIT 4;'''


class Issuewrapper:

    @classmethod
    def response_jsonify(cls, assistant_response):
        if len(assistant_response) == 5:
            a = jsonify({
                        "Result": assistant_response[0],
                        "Source_Document": assistant_response[2],
                        })

        else:
            a = jsonify({"Result": assistant_response, "Source_Document":['','']})
            print(ConversationHandler.session['history'])

        return a
    
    def issue_rag_response(self, user_input, prompt = None):
        assistant_response = ConversationHandler.process_prompt(user_input, issue.vector_db, gen_llm, prompt)
        assistant_response = Issuewrapper.response_jsonify(assistant_response)
        return assistant_response
    
    def browse_rapper(self, category, subcategory, string):
        response_data = {
            'Similar_search': br.list_view_search_documents(category, subcategory, string),
            'Semantic_search': br.list_view_semantic_search_documents(category, subcategory, string),
                        }
        
        return jsonify({
            "status": "success",
            "data": {
                "documents": response_data
            }
        })
    
    def get_action_items(self,issue_id):
        query = file_name_query.format(issue_id=issue_id)
        file_name = state_db.execute_query(query)[0][0]

        return file_name
    
    def ticket_information(self,file_name):
        query = ticket_info_query.format(file_name=file_name)
        result = state_db.execute_query(query)[0]


        if result:
            # Create a dictionary from the query result
            result_dict = {
                'Reporter': result[0],
                'url': result[1],
                'created_at': str(result[2]),
                'state': result[3],
                'closed_at': 'not_closed' if result[4] is None else result[4],
                'Title':result[5],
                'Ticket_id': result[6]
            }
            return result_dict
        else:
            return "error Ticket not found"
        
    def get_short_brief_summary(self,file_name):
        query = ticket_short_brief_query.format(file_name=file_name)
        sb_summary = state_db.execute_query(query)[0]

        return sb_summary
    
    def get_simiar_ticket(self, file_name):
        query = similar_seach_query.format(file_name=file_name)
        print(query)
        # results = SearchSimilarHandler.retrieve_document(file_name, query)
        results = state_db.execute_query(query)
        formatted_results=[]
        for result in results:
            formatted_result = {
                "issue_id": result[0],
                "title": result[1],
                "creation_date": str(result[2]),
                "status": result[3],
                "ticket_link_on_gitlab": result[4],
                "Summary":result[5],
                "Action_items":result[7],
                "Key_terms":result[6],
                "Action_resolution":result[8]
            }
            formatted_results.append(formatted_result)

        json_data = json.dumps(formatted_results, indent=4)
        return json_data
    
    def ticket_reference_docs(self, file_name):
        short_summary = self.get_short_brief_summary(file_name)
        print('7777777777777777777777777777777777777777777777777777777777777777777777777777777')
        print(short_summary[0])
        response=self.issue_rag_response(short_summary[0], prompt.Similarticket_Prompt_Reference_Documents)
        return response

                


