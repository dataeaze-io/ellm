
from flask import request, jsonify
import pandas as pd
import fitz
import math
from utils.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import DZChatHistoryWrapper
from app_platform.dz_graphdb import DZGraphDatabaseHandler
from app_platform.dz_vectordb import DZVectorDatabaseHandler
from app_platform.generate.dz_generate import DZGeneratorHandler
from app_platform.RAG.dz_rag_handler import DZRAGHandler
from command.dz_command import DZCommandHandler
from app_platform.dz_embedding_model import DZEmbeddingModel
from app_platform.retrieve.dz_retrieve import DZRetrieveHandler
from domain.dz_domain import DZDomainHandler
from utils.prompt import RAG_TEMPLATE, CHECKLIST_TEMPLATE


class DZChatBot:
    def __init__(self, config, session) -> None:
        self.session = session
        self.cfg = config
        self.chat_history = DZChatHistoryWrapper()
        self.vector_db = DZVectorDatabaseHandler(config=self.cfg)
        self.graph_db = DZGraphDatabaseHandler(config=self.cfg)
        self.embedding_model = DZEmbeddingModel(config=self.cfg).load()
        self.retriever = DZRetrieveHandler(config=self.cfg)
        self.generator = DZGeneratorHandler(config=self.cfg)
        self.rag = DZRAGHandler(config= self.cfg)
        self.domain = DZDomainHandler(config=self.cfg, session=self.session, vector_db=self.vector_db, embedding_model=self.embedding_model)

    def start_session(self):
        if "history" not in self.session.keys():
            print("initialized history")
            self.session["history"] = []
        if "mode" not in self.session.keys():
            self.session["mode"] = "search"
        if "topic" not in self.session.keys():
            self.session["topic"] = "global"

            self.chat_bot = DZChatBot(config=self.cfg, session=session)

    def response_jsonify(self, assistant_response):
        if len(assistant_response) == 5:
            a = jsonify({
                        "asstresponse": assistant_response[0],
                        "pdf_link": assistant_response[2],
                        "pdf_name": assistant_response[4],
                        "page_num": assistant_response[3],
                        "distance": assistant_response[1],
                        })
        elif len(assistant_response) == 3:
            a = jsonify(
                {
                    "action": assistant_response[0],
                    "prevdeadline": assistant_response[1],
                    "newdeadline": assistant_response[2]
                }
            )
        elif len(assistant_response) == 7:
            a = jsonify(
                {
                    "circular_list" : assistant_response[0],
                    "date_list" : assistant_response[1],
                    "title_list" : assistant_response[2], 
                    "deadline_list" : assistant_response[3],
                    "status_list" : assistant_response[4],
                    "recipient_list": assistant_response[5],
                    "sender_list" : assistant_response[6]
                }
            )
            return a

        else:
            a = jsonify({"asstresponse": assistant_response})
        print("a is",a ,flush=True)
        return a
    
    def update_history(self, conversation,session):
        if session['mode'] == 'search':
            session['history'] = [conversation]
        elif session['mode'] == 'chat':
            session['history'].append(conversation)

    def get_response(self):
        self.start_session()
        user_input = request.json["user_input"]
        response = self.process_prompt(user_input, self.session)
        return response
    
    def process_prompt(self, user_input, session):
        if user_input[0] == '/':
            print(user_input, flush=True)
            if user_input == '/checklist':
                user_input = CHECKLIST_TEMPLATE.format(text=session["history"][0][1])
                assistant_response = self.generator.generate_response(user_input)
                return self.response_jsonify(assistant_response=assistant_response)
            elif user_input == '/chat':
                session['mode'] = 'chat'
                session['history'] = []
                return self.response_jsonify(['You are in Chat mode.'])
            elif user_input == '/search':
                session['mode'] = 'search'
                return self.response_jsonify(['You are in Search mode.'])
            elif user_input == '/changes':
                command = DZCommandHandler("Changes")
                response = command.run(graph_db = self.graph_db, context=session.get('context_document', None))
                return self.response_jsonify(response)
            elif user_input == '/references':
                # response = reference_command.run(context = session.get('context_document'))
                # return response
                pass
            elif user_input == '/action':
                # response = action_command.run(metadata_df = pd.read_csv(cfg.CSV_PATH), context = session.get('context_document'))
                # return response
                pass
            elif user_input == '/compliance':
                command = DZCommandHandler("Compliance")
                response = command.run(metadata_df = pd.read_csv(self.cfg.CSV_PATH))
                return self.response_jsonify(response)
                # pass
            elif user_input == '/help':
                command = DZCommandHandler("Help")
                response = command.run()
                return self.response_jsonify(response)
            elif user_input == '/new':
                # response = new_command.run(session = session)
                # return response
                pass
            elif user_input == '/info':
                pass
                # response = info_command.run()
                # return response

        elif user_input[0] == '@':
            if user_input == "@Accounting Standards":
                session['topic'] = 'Accounting Standards'
                tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
                return self.response_jsonify([tex])
            elif user_input == "@Asset Liability Management":
                session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability Management guidelines prescribed by RBI"
                return self.response_jsonify([tex])
            elif user_input == "@Financial statements":
                session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
                return self.response_jsonify([tex])
            elif user_input == "@Credit card":
                session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card guidelines prescribed by RBI"
                return self.response_jsonify([tex])
            else:
                session['topic'] = 'global'
                tex = "Now you can ask questions about any RBI guidelines"
                return self.response_jsonify([tex])
            

        else:
            assistant_response = self.process_nonmode_prompt(user_input, session)
            return assistant_response
        
    def process_nonmode_prompt(self, question, session):
        citation = self.get_citation(question, session)

        if session['mode'] == 'search':
            context = ""
            for i in citation[0]:
                context = context+i
            user_input = RAG_TEMPLATE.format(context=context, question=question)
            response=self.generator.generate_response(user_input)
            self.update_history((question, response),session)
            print(session["history"], flush=True)
            assistant_response=self.response_jsonify([response,citation[1],citation[2],citation[3],citation[4]])

        elif session['mode'] == 'chat':
            db = self.domain.get_vector_db()
            assistant_response = self.rag.rag_handler(db, session["history"], question,self.retriever, self.generator)
            self.update_history((question, assistant_response),session)
            print(session["history"], flush=True)
            assistant_response=self.response_jsonify([assistant_response])
        return assistant_response

    def get_citation(self, user_input, session):
        vector_db = self.domain.get_vector_db()
        docs_and_scores = self.retriever.retrieve_chunks(question=user_input, vector_db= vector_db)
        context = []
        distance=[]
        pdf_path = []
        page = []
        pdf_name = []
        pdf_url = []
        for i,D in docs_and_scores:
            i = dict(i)
            context.append(i['page_content'])
            distance.append(D)
            pdf_path.append(i['metadata']['source'])
            pdf_name.append(i['metadata']['file_name'])
            page.append(i['metadata']['page'])
        distance =["{:.0%}".format(1 / math.exp(i)) for i in distance]
        for i in range(len(context)):
                save_path = self.cfg["SAVE_PATH"]
                file_path = self.highlight_chunk(text_instances=context[i], pdf_path=pdf_path[i], save_path=save_path+'/'+pdf_path[i].split('/')[-1], page_number=page[i])
                pdf_url.append(f"http://localhost:80/test/{pdf_path[i].split('/')[-1]}#page={page[i]+1}")

        page = [i + 1 for i in page]
        return(context, distance, pdf_url,page, pdf_name)
    
    def highlight_chunk(self, text_instances, pdf_path, save_path, page_number):
        doc = fitz.open(pdf_path)
        page = doc[page_number]
        text_instances = page.search_for(text_instances)
        for inst in text_instances:
            highlight = page.add_highlight_annot(inst)
            highlight.update()
        doc.save(save_path, garbage=4, deflate=True, clean=True)
        return save_path










#----------Chat-History-------------------

    def delete_chat(self):
        username= self.session.get('profile', {}).get('email')
        data = request.get_json(force =True)
        print("data...",data)
        return jsonify(self.chat_history.delete_chat(username,data))
        
    
    def save_chat(self):
        username= self.session.get('profile', {}).get('email')
        data = request.get_json(force=True)
        return self.chat_history.save_chat(username,data)

    def get_chats_for_user(self):
        username = self.session.get('profile', {}).get('email')
        return jsonify(self.chat_history.get_chats_for_user(username))

    
    def get_specific_chats(self):
        username = self.session.get('profile', {}).get('email')
        return (self.chat_history.get_specific_chats(username,self.session))
    
    def set_chatnames(self):   
        data = request.get_json()
        return self.chat_history.set_chatnames(self.session,data)        
