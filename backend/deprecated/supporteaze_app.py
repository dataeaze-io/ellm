
#-------------------Flask import
from flask import Flask, redirect, url_for,  jsonify, request, session, abort
import json
#----------Issue Wrapper import
from core.state_db_manager import DZStateDBManager
from domain.support_functional_blocks.issue_wrapper import DZIssuewrapper
from domain.support_functional_blocks.issue_handler import DZIssueHandler
from utils.functional_blocks.conversation_handler import DZConversationHandler
from utils.non_functional_block.browse.browse_documents import DZBrowseDocuments
from domain.support_functional_blocks.support_dashboard import DZSupportDashboard

import config.config as cfg

from utils.authentication.auth_decorator import login_required
from utils.authentication.google_auth import DZGoogleAuth

from application.application import DZApplication

class DZSupporteazeApp(DZApplication):

    def __init__(self, env_prefix, settings, secret) -> None:
        super().__init__(env_prefix=env_prefix, settings= settings, secret=secret)
        self.app_configuration(self.app)
        self.register_routes()
        self.issue_wrapper = DZIssuewrapper()
        self.support_dashboard = DZSupportDashboard()

    def register_routes(self):
        self.app.route("/authorize")(self.authorize)
        self.app.route("/login", methods=["GET", "POST"])(self.login)
        self.app.route("/logout", methods=["GET", "POST"])(self.logout)
        self.app.route("/chat")(self.chat)
        self.app.route("/")(self.index)
        self.app.route('/get_document_name', methods=['GET'])(self.chat_bot)
        self.app.route("/browse")(self.browse)
        self.app.route("/dashboard")(self.dashboard)
        self.app.route("/ticketdisplay")(self.ticketdisplay)
        self.app.route("/ticket")(self.ticket)
        self.app.route("/register")(self.register)
        self.app.route('/get_dashboard_data', methods=['GET'])(self.get_dashboard_data)
        self.app.route('/set_filename_session', methods=['POST'])(self.set_filename_session)
        self.app.route('/get_ticketdetails', methods=['GET'])(self.get_ticketdetails)
        self.app.route('/get_reference_document', methods=['GET'])(self.get_reference_document_ticket)
        self.app.route("/summary",methods=["GET"])(self.get_short_brief_summary_ticket)
        self.app.route("/doc_analyser/docstack/similarticket", methods=["GET"])(self.get_similar_document_stacks_endpoint)
        self.app.route("/llm/support/issue_details_reference_documents", methods=["GET"])(self.get_issue_details_reference_documents)
        self.app.route("/llm/browse/search", methods=["POST"])(self.list_view_search_documents)
        self.app.route("/get-action-items", methods=["POST"])(self.get_action_items_for_ticket)
        # self.app.route('/azure-login')(self.azure_login)
        # self.app.route('/azurelogin/authorized')(self.authorized)
        # self.Azure.tokengetter(self.get_microsoft_oauth_token)

    def login(self):
        return self.authentication.authentication_obj.login()
    
    def authorize(self):
        return self.authentication.authentication_obj.authorize(session= session, audit=self.audit, user_management= self.user_management)
        
    def logout(self):
        return self.authentication.authentication_obj.logout(session=session, audit = self.audit)


    @login_required
    def chat(self):
        self.app.logger.info(f"Session Data in Chat: {session}")
        return self.app.send_static_file("index.html")

    # @login_required
    def browse(self):
        return self.app.send_static_file("index.html")

    # @login_required
    def dashboard(self):
        return self.app.send_static_file("index.html")

    # @login_required
    def ticketdisplay(self):
        return self.app.send_static_file("index.html")

    # @login_required
    def ticket(self):
        return self.app.send_static_file("index.html")

    def register(self):
        return self.app.send_static_file("index.html")

    def index(self):
        chat1 = DZConversationHandler(session)
        return self.app.send_static_file("index.html")
    
    def chat_bot(self):
        chat1 = DZConversationHandler(session)
        question = request.args.get('text')
        ans=self.issue_wrapper.issue_rag_response(str(question),session)
        return ans
    

    
    def set_filename_session(self):
        if not request.json or 'filename' not in request.json:
            abort(400)
        session['doc_name'] = request.json['filename']
        # Add any additional processing if necessary
        return jsonify({'status': 'success', 'message': 'Filename set in session'}), 200


    def get_ticketdetails(self):
        """
        Retrieve ticket details based on the stored document name in the session.

        Returns:
            A JSON response containing ticket details.
        """
        docstack_name = session.get('doc_name')
        # Extracting the ID from the JSON file name (assuming the format is 'id.json')
        # doc_id = int(docstack_name.split('.')[0])
        result_dict=self.issue_wrapper.ticket_information(docstack_name)
    
        return jsonify(result_dict)


    def get_reference_document_ticket(self):
        """
        Retrieve a reference document related to the current session's document.

        This route downloads a document from an S3 bucket, loads it, and initiates a chat conversation
        based on the content of the document.

        Returns:
            A JSON response containing the result of the chat conversation.
        """
        docstack_name = session.get('doc_name')
        result= self.issue_wrapper.ticket_reference_docs(docstack_name,session)
        return result


    def get_short_brief_summary_ticket(self):
        docstack_name = session.get('doc_name')
    
        one_line_summary=self.issue_wrapper.get_short_brief_summary(docstack_name)
        response = {
            "response1": [one_line_summary[0]], 
            "response2": one_line_summary[1], 
        }

        return jsonify(response)

    def get_similar_document_stacks_endpoint(self):
        docstack_name = session.get('doc_name')
        final_result = self.issue_wrapper.get_simiar_ticket(docstack_name)
        response_data = {
            "similar_documents": final_result,
        }

        # Ensure that the "similar_documents" value is a proper JSON array
        response_data["similar_documents"] = json.loads(response_data["similar_documents"])

        return jsonify(response_data)



    
    def get_issue_details_reference_documents(self):
        docstack_name = session.get('doc_name')
        # docstack_name="issue_12003.json"
        result = self.issue_wrapper.issue_details_refernece_docs(docstack_name)

        records = []
        for row in result:
            # Replace double curly braces with single ones and parse the JSON strings
            try:
                what_issue = json.loads(row[0].replace('{{', '{').replace('}}', '}'))
            except json.JSONDecodeError:
                what_issue = {}
            try:
                why_issue = json.loads(row[1].replace('{{', '{').replace('}}', '}'))
            except json.JSONDecodeError:
                why_issue = {}
            try:
                how_issue = json.loads(row[2].replace('{{', '{').replace('}}', '}'))
            except json.JSONDecodeError:
                how_issue = {}

            records.append({
                'what_issue': {
                    'Result': what_issue.get('Result', ''),
                    'Source_Document': what_issue.get('Source_Document', [])
                },
                'why_issue': {
                    'Result': why_issue.get('Result', ''),
                    'Source_Document': why_issue.get('Source_Document', [])
                },
                'how_issue': {
                    'Result': how_issue.get('Result', ''),
                    'Source_Document': how_issue.get('Source_Document', [])
                }
            })

        return jsonify(records)

    
    def list_view_search_documents(self):
        """
        Perform a search for documents in list view.

        This route takes JSON data containing categories, sub-categories, and a search string.
        It returns a JSON response containing the results of both similar and semantic searches.

        Returns:
            A JSON response containing the results of similar and semantic searches.
        """
        data = request.get_json()
        categories = data.get("categories")
        sub_categories = data.get("sub_categories") 
        search_string = data.get("search_string")
        response = self.issue_wrapper.browse_rapper(categories,'', search_string)
        return response
   

    def get_action_items_for_ticket(self):
        """
        Retrieve action items for a specific ticket.

        This route takes JSON data containing an issue ID and returns a JSON response
        containing the retrieved action items for the specified ticket.

        Returns:
            A JSON response containing the status and action items.
        """
        data = request.get_json()
        issue_id = data.get("issue_id")
        action_items=self.issue_wrapper.get_action_items(issue_id)

        
        return jsonify({
            "status": "success",
            "action_items": action_items
        })
    
    
    def get_dashboard_data(self):
        """
        Retrieve data for the dashboard.

        This route fetches data for the dashboard and returns it in a JSON response.

        Returns:
            A JSON response containing data for the dashboard.
        """
        result = self.dashboardsupport_dashboard.dashboard_data()
        return jsonify(result)

