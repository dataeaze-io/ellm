
from flask import request, jsonify
import pandas as pd
from utils.non_functional_block.chat_history.llm_core_chat_history_manager_wrapper import DZChatHistoryWrapper
from app_platform.dz_graphdb import DZGraphDatabaseHandler
from app_platform.dz_vectordb import DZVectorDatabaseHandler
from app_platform.generate.dz_generate import DZGeneratorHandler
from app_platform.RAG.dz_rag_handler import DZRAGHandler
from command.dz_command import DZCommandHandler
from app_platform.dz_embedding_model import DZEmbeddingModel
# from app_platform.retrieve.dz_retrieve import DZRetrieveHandler
from domain.dz_domain import DZDomainHandler
from utils.session_handler import DZSessionHandler
from retriever import global_retriever,sebi_retriever, fin_retriever, asset_retriever, creditcard_retriever, accounting_retriever

class DZChatBot:
    def __init__(self, config, session) -> None:
        self.session = session
        self.cfg = config
        self.chat_history = DZChatHistoryWrapper()
        self.vector_db = DZVectorDatabaseHandler(config=self.cfg)
        self.graph_db = DZGraphDatabaseHandler(config=self.cfg)
        self.embedding_model = DZEmbeddingModel(config=self.cfg).load()
        # self.retriever = DZRetrieveHandler(config=self.cfg)
        self.generator = DZGeneratorHandler(config=self.cfg)
        self.rag = DZRAGHandler(config= self.cfg)
        self.domain = DZDomainHandler(config=self.cfg, session=self.session, vector_db=self.vector_db, embedding_model=self.embedding_model)
        # self.session_handler = DZSessionHandler(session=session)



    def get_response(self):
        # self.session_handler.start_session(session=self.session)
        if "history" not in self.session.keys():
            print("initialized history")
            self.session["history"] = []
        if "mode" not in self.session.keys():
            self.session["mode"] = "search"
        if "topic" not in self.session.keys():
            self.session["topic"] = "global"

        user_input = request.json["user_input"]
        if user_input[0] == '/':
            command = DZCommandHandler(user_input[1:].capitalize())
            response = command.run(user_input=user_input, generator=self.generator, session=self.session, retriever=self.get_vector_db(), cfg = self.cfg, rag = self.rag, graph_db = self.graph_db, metadata_df = pd.read_csv(self.cfg.CSV_PATH))

        elif user_input[0] == "@":
            text = self.get_topic_response(user_input=user_input)
            response = jsonify({"asstresponse": text})
        else:
            command = DZCommandHandler(self.session["mode"].capitalize())
            response = command.run(user_input=user_input, generator=self.generator, session=self.session, retriever=self.get_vector_db(), cfg = self.cfg, rag = self.rag, embedding_model = self.embedding_model)
        return response
    
    def get_vector_db(self):
        if self.session['topic'] == 'global':
            vector_db_handler = global_retriever
        elif self.session['topic'] == "Accounting Standards":
            vector_db_handler = accounting_retriever
        elif self.session['topic'] == "Credit card":
            vector_db_handler = creditcard_retriever
        elif self.session['topic'] == "Asset Liability Management":
            vector_db_handler = creditcard_retriever
        return vector_db_handler
    
    def get_topic_response(self, user_input):
        if user_input == "@Accounting Standards":
            self.session['topic'] = 'Accounting Standards'
            tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
            return tex
        elif user_input == "@Asset Liability Management":
            self.session["topic"] = "Asset Liability Management"
            tex = "Now you can ask your query about Asset Liability Management guidelines prescribed by RBI"
            return tex
        elif user_input == "@Financial statements":
            self.session["topic"] = "Financial statements"
            tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
            return tex
        elif user_input == "@Credit card":
            self.session["topic"] = "Credit card"
            tex = "Now you can ask your query about Credit card guidelines prescribed by RBI"
            return tex
        else:
            self.session['topic'] = 'global'
            tex = "Now you can ask questions about any RBI guidelines"
            return tex


    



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
