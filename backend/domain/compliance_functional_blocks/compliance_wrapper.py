from flask import jsonify
import pandas as pd
from app_platform.dz_vectordb import AbstractVectorDB
from app_platform.retrieve.retrieve import DZAbstractRetrieve
from app_platform.generate.generate import DZAbstractGenerate
from app_platform.dz_embedding_model import DZEmbeddingModel
from app_platform.RAG.dz_rag_handler import DZRAGHandler
from app_platform.dz_graphdb import DZGraphDatabaseHandler
from utils.functional_blocks.prompt_manager import DZPromptManager
from command.dz_command import DZCommandHandler
from utils.prompt import RAG_TEMPLATE, CHECKLIST_TEMPLATE
import math




class DZComplianceWrapper:

    def __init__(self,config, vector_db: AbstractVectorDB, retriever: DZAbstractRetrieve, generator: DZAbstractGenerate, embedding_model: DZEmbeddingModel, rag: DZRAGHandler, graph_db: DZGraphDatabaseHandler) -> None:
        self.global_vector_db = vector_db.load(db_path="/home/user/LLM/dz/compliance_db1", embedding_model=embedding_model)
        self.accounting_standard = vector_db.load(db_path="/home/user/LLM/dz/compliance_db1", embedding_model=embedding_model)
        self.retriever = retriever
        self.generator = generator
        self.rag = rag
        self.graph_db = graph_db
        self.prompt_manager = DZPromptManager()
        self.config = config
        self.csv_file = self.config.CSV_PATH

        # print("################################",session)


    def start_session(self, session):
        if "history" not in session.keys():
            print("initialized history")
            session["history"] = []
        if "mode" not in session.keys():
            session["mode"] = "search"
        if "topic" not in session.keys():
            session["topic"] = "global"


    def get_topic(self, session):
        if session['topic'] == 'global':
            vector_db_handler = self.global_vector_db
        elif session['topic'] == "Accounting Standards":
            vector_db_handler = self.accounting_standard
        elif session['topic'] == "Credit card":
            vector_db_handler = self.accounting_standard
        elif session['topic'] == "Asset Liability Management":
            vector_db_handler = self.accounting_standard
        return vector_db_handler
    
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
    
    def process_prompt(self, user_input, session):
        if user_input[0] == '/':
            print(user_input, flush=True)
            if user_input == '/checklist':
                user_input = CHECKLIST_TEMPLATE.format(text=session["history"][0][1])
                assistant_response = self.generator.generate_response(user_input)
                return self.response_jsonify(assistant_response=assistant_response)
                # return checklist_command.run(history = session['history'], gen_llm = gen_llm)
            elif user_input == '/chat':
                session['mode'] = 'chat'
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
                response = command.run(metadata_df = pd.read_csv(self.csv_file))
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
            assistant_response=self.response_jsonify([response,citation[1],citation[2],citation[3],citation[4]])

        elif session['mode'] == 'chat':
            db = self.get_topic(session=session)
            assistant_response = self.rag.rag_handler(db, session["history"], question,self.retriever, self.generator)
            self.update_history((question, assistant_response),session)
            assistant_response=self.response_jsonify([assistant_response])
            # print("assistan tresponse",assistant_response)
        return assistant_response
    
    def get_citation(self, user_input, session):
        vector_db = self.get_topic(session=session)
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
                save_path = self.config["SAVE_PATH"]
                file_path = self.prompt_manager.highlight_chunk(text_instances=context[i], pdf_path=pdf_path[i], save_path=save_path+'/'+pdf_path[i].split('/')[-1], page_number=page[i])
                pdf_url.append(f"http://localhost:80/test/{pdf_path[i].split('/')[-1]}#page={page[i]+1}")

        page = [i + 1 for i in page]
        return(context, distance, pdf_url,page, pdf_name)



