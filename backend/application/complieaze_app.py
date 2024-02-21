import pdfplumber
from langchain import LLMChain
from flask import Flask, redirect, url_for, request, session, jsonify
from flask_session import Session
import requests
from werkzeug.middleware.proxy_fix import ProxyFix

# from langchain.chains import ConversationalRetrievalChain
from langchain.prompts.prompt import PromptTemplate
import os
import pandas as pd
#-------------------Flask import
from flask import request, session, jsonify
from utils.authentication.auth_decorator import login_required
# from domain.compliance_functional_blocks.compliance_wrapper import DZComplianceWrapper
# from app_platform.dz_embedding_model import DZEmbeddingModel
# from app_platform.dz_vectordb import DZVectorDatabaseHandler
# from app_platform.retrieve.dz_retrieve import DZRetrieveHandler
# from app_platform.generate.dz_generate import DZGeneratorHandler
# from app_platform.RAG.dz_rag_handler import DZRAGHandler
from utils.authentication.dz_authentication import DZAuthentication
from utils.authentication.google_auth import DZGoogleAuth
# from app_platform.dz_graphdb import DZGraphDatabaseHandler
# from utils.authentication.dz_authentication import login_required

from utils.chatbot import DZChatBot
#----non functional blocks imports
from utils.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import DZChatHistoryWrapper
from utils.non_functional_block.user_management.user_management_wrapper import DZUserManagementWrapper
from utils.non_functional_block.metering.llm_metering_manager_wrapper import DZLLMMeteringManagerWrapper
from utils.non_functional_block.audit.llm_audit_manager_wrapper import DZLLMAuditManagerWrapper
from utils.non_functional_block.Usage_limit_controller.usage_limit_controller_wrapper import DZUsageLimitControllerWrapper


from dynaconf import Dynaconf

from application.application import DZApplication

class DZComplieazeApp(DZApplication):

    def __init__(self, env_prefix, settings, secret) -> None:
        self.cfg = Dynaconf(envvar_prefix=env_prefix,
                            settings_files=[settings,secret]
                            )
        self.app = Flask(__name__, static_folder=os.path.abspath(os.path.realpath(self.cfg.COMPLIEAZE_FRONTEND_STATIC_FOLDER)),
                          static_url_path="/")
        # self.embedding_model = DZEmbeddingModel(config=self.cfg).load()
        # self.vector_db = DZVectorDatabaseHandler(config=self.cfg)
        # self.retriever = DZRetrieveHandler(config=self.cfg)
        # self.generater = DZGeneratorHandler(config=self.cfg)
        # self.rag = DZRAGHandler(config= self.cfg)
        # self.graph_db = DZGraphDatabaseHandler(config=self.cfg)
        self.app_configuration(self.app)
        self.chat_bot = DZChatBot(config=self.cfg, session=session)
        # self.complieaze_wrapper = DZComplianceWrapper(config=self.cfg, vector_db=self.vector_db, retriever=self.retriever, generator=self.generater, embedding_model=self.embedding_model, rag=self.rag, graph_db= self.graph_db)
        self.audit = DZLLMAuditManagerWrapper()
        self.user_management = DZUserManagementWrapper(cfg=self.cfg)
        self.authorizer = DZAuthentication(cfg=self.cfg, app=self.app, audit = self.audit, user_management=self.user_management, session=session)
        # self.chat_history = DZChatHistoryWrapper()
        self.metering = DZLLMMeteringManagerWrapper(cfg=self.cfg)
        self.usage_limit_controller = DZUsageLimitControllerWrapper()
        self.register_routes()  

    def app_configuration(self, app):
        app.secret_key = self.cfg.Complieaze_secret_key
        app.config["SESSION_PERMANENT"] = False
        app.config["SESSION_TYPE"] = "filesystem"
        app.config["SESSION_USE_SIGNER"] = True 
        app.after_request(self.allow_cors)
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
        Session(app)   
            

    def allow_cors(self, response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers[
            "Access-Control-Allow-Headers"
        ] = "Content-Type"  
        return response     


    def register_routes(self):
        self.app.route("/get_response", methods=["GET", "POST"])(self.chat_bot.get_response)
        self.app.route("/chat")(self.chat_display)
        self.app.route("/")(self.index)
        self.app.route("/get_chatnames", methods=["GET"])(self.chat_bot.get_chats_for_user)
        self.app.route("/get_messages", methods=["GET"])(self.chat_bot.get_specific_chats)
        self.app.route("/delete_chat", methods=["POST"])(self.chat_bot.delete_chat)
        self.app.route("/save_chat", methods=["POST"])(self.chat_bot.save_chat)
        self.app.route("/get_chatnames_api", methods=["POST"])(self.chat_bot.set_chatnames)
        self.app.route("/dz/assistant/metering/get_total_tokens_count_for_user", methods=["GET"])(self.get_total_tokens_count_for_user)
        self.app.route("/dz/assistant/metering/get_tokens_count_for_user_in_timerange", methods=["GET"])(self.get_tokens_count_for_user_in_timerange)
        self.app.route('/dz/assistant/usage_limit_controller/get_plans_list', methods=['GET'])(self.get_plans_list)
        self.app.route('/dz/assistant/usage_limit_controller/get_user_current_plan', methods=['GET'])(self.get_user_current_plan)
        self.app.route('/dz/assistant/usage_limit_controller/get_user_plan_usage', methods=['GET'])(self.get_user_plan_usage)
        self.app.route('/dz/assistant/usage_limit_controller/check_plan_limit_reached_for_user', methods=['GET'])(self.check_plan_limit_reached_for_user)
        self.app.route('/update-session', methods=['POST'])(self.update_session)
        # login_required(self.chat_display)
        # self.authorizer.login_required(self.chat_display)


    # @login_required
    def chat_display(self):
        return self.app.send_static_file("index.html")
    

    def index(self):
        return self.app.send_static_file("index.html")
    

    def update_session(self):
        data = request.json
        session['context_document'] = data.get('circularName')
        print(data.get('circularName'))
        return jsonify(message='Session variable set')


    # def chat_bot(self):
    #     self.complieaze_wrapper.start_session(session)
    #     user_input = request.json["user_input"]
    #     response = self.complieaze_wrapper.process_prompt(user_input, session)
    #     return response
    
    
    # def delete_chat(self):
    #     username= session.get('profile', {}).get('email')
    #     data = request.get_json(force =True)
    #     print("data...",data)
    #     return jsonify(self.chat_history.delete_chat(username,data))
        
    
    # def save_chat(self):
    #     username= session.get('profile', {}).get('email')
    #     data = request.get_json(force=True)
    #     return self.chat_history.save_chat(username,data)

    # def get_chats_for_user(self):
    #     username = session.get('profile', {}).get('email')
    #     return jsonify(self.chat_history.get_chats_for_user(username))

    
    # def get_specific_chats(self):
    #     username = session.get('profile', {}).get('email')
    #     return (self.chat_history.get_specific_chats(username,session))
    
    # def set_chatnames(self):   
    #     data = request.get_json()
    #     return self.chat_history.set_chatnames(session,data)


  
# #-----------------metering api ---------------------
    
    def get_total_tokens_count_for_user(self):
        username = session.get('profile', {}).get('email')
        result = self.metering.get_total_tokens_count_for_user(username)
        print("resultttt...",result)
        return jsonify(result)

    
    def get_tokens_count_for_user_in_timerange(self):
        username = session.get('profile', {}).get('email')
        timerange = request.args.get('time_range')
        result = self.metering.get_tokens_count_for_user_in_timerange(username,timerange)
        return jsonify(result)


    #-----usage limit controller api-------------------
    def get_plans_list(self):
        plans_list = self.usage_limit_controller.get_plans_list()
        print(plans_list)
        return jsonify(plans_list)

    
    def get_user_current_plan(self):
        username = session.get('profile', {}).get('email')
        if not username:
            # Handle the case when user_id is not present in the session
            return jsonify({"error": "User ID not found in session"}), 400
        user_current_plan = self.usage_limit_controller.get_user_current_plan(username)
        if not user_current_plan:
            # Handle the case when the user does not have a current plan
            return jsonify({"message": "User does not have a current plan"}), 404
        return jsonify(user_current_plan)

    
    def get_user_plan_usage(self):
        user_id = session.get('profile', {}).get('email')
        user_plan_usage = self.usage_limit_controller.get_user_plan_usage(user_id)
        return jsonify(user_plan_usage)

    
    def check_plan_limit_reached_for_user(self):
        user_id = session.get('profile', {}).get('email')
        plan_limit_reached = self.usage_limit_controller.check_plan_limit_reached_for_user(user_id)
        return jsonify(plan_limit_reached)


    

##############################GraphDB
    
    # def extract_html(self, output):
    #     start_marker = '```html'
    #     end_marker = '```'
    #     start_index = output.lower().find(start_marker)
    #     if start_index != -1:
    #         # Adjust the start_index to exclude '```json'
    #         start_index += len(start_marker)
            
    #         # Extract the content from '```json' onwards
    #         content_after_start = output[start_index:]
            
    #         # Find the end of the code block
    #         end_index = content_after_start.find(end_marker)
    #         if end_index != -1:
    #             # Extract the content within the code block
    #             result_text = content_after_start[:end_index].strip()
    #             result_text = result_text.replace('"', '\\"')
    #         else:
    #             print(output)
    #             result_text = "The was an error extracting the text"
    #     else:
    #         print(output)
    #         result_text = "The was an error extracting the text"

    #     return result_text
        
    # def read_pdf_file(self, file_name):
    #     text = ""
    #     with pdfplumber.open(file_name) as pdf:
    #         print(pdf.pages)
    #         for page in pdf.pages:
    #             page_text = page.extract_text()
    #             text += page_text
    #     return text
    
    # def update_session(self):
    #     data = request.json
    #     session['context_document'] = data.get('circularName')
    #     print(data.get('circularName'))
    #     return jsonify(message='Session variable set')
    
    # def explanation(self):
    #     circ1_text = " "
    #     circ2_text = " "
    #     data = request.json
    #     start_node = data.get('startNode')
    #     end_node = data.get('endNode')
    #     print(start_node, end_node)
    #     explain_query = f"""
    #     match (c:Circulars {{normalized_name:"{start_node}"}})-[r:makes_changes_to]-> (c2:Circulars {{normalized_name: "{end_node}"}})
    #     return r.explanation_final as Explanation
    # """
    #     try:
    #         with self.neo4j_driver.session() as neo_session:
    #             result = neo_session.run(explain_query)
    #             data = result.data()
    #         if data[0]['Explanation']:
    #             print(data[0]['Explanation'])
    #             return jsonify(data[0]['Explanation'])
    #         else:
    #             file1_name = self.path_csv.loc[self.path_csv['Circular number'] == start_node, 'File Name'].values[0]
    #             file2_name = self.path_csv.loc[self.path_csv['Circular number'] == end_node, 'File Name'].values[0]
    #             circ1_path = os.path.join(self.cfg.SEBI_ALL_PDFS, file1_name)
    #             circ2_path = os.path.join(self.cfg.SEBI_ALL_PDFS, file2_name)
    #             # if os.path.exists(circ1_path) and os.path.exists(circ2_path):
    #             circ1_text = self.read_pdf_file(circ1_path)
    #             circ2_text = self.read_pdf_file(circ2_path)
    #             prompt = PromptTemplate(template=explanation_prompt, input_variables=["circular1","circular2"])
    #             explanation_chain = LLMChain(llm=self.llm, prompt=prompt)
    #             explanation_result = explanation_chain.run(circular1 = circ1_text, circular2 = circ2_text)
    #             if cfg.MODEL_PATH == "gpt-4-1106-preview":
    #                 explanation_result = self.extract_html(explanation_result)
    #             if explanation_result == "The was an error extracting the text":
    #                 return jsonify("We encountered an error, please try again.")
    #             update_query = f"""MATCH (c:Circulars {{normalized_name:"{start_node}"}})-[r:makes_changes_to]->(c2:Circulars {{normalized_name: "{end_node}"}})
    #             SET r.explanation_final = "{explanation_result}"
    #             """
    #             with self.neo4j_driver.session() as neo_session:
    #                 neo_session.run(update_query)
    #             return jsonify(explanation_result)

    #     except Exception as e:
    #         print(e)
    #         return jsonify("The changed document is not accessible")

