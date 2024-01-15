from langchain.prompts.prompt import PromptTemplate
from app.core.llm_generator import LLMGenerator
from app.config.prompt import CHECKLIST_TEMPLATE
from langchain import LLMChain
from langchain.chains import ConversationalRetrievalChain
from app.core.vector_creator import VectorCreator
from langchain.vectorstores import FAISS
import re

import app.config.config as cfg
from app.core.rag_manager import RAGManager
from app.functional_blocks.prompt_manager import PromptManager

from flask import session


class ConversationHandler:
    session = {}

    def __init__(self) -> None:
        if "history" not in ConversationHandler.session.keys():
            print("initialized history")
            ConversationHandler.session["history"] = []

        if "mode" not in ConversationHandler.session.keys():
            ConversationHandler.session["mode"] = "search"
        
        if "topic" not in ConversationHandler.session.keys():
            ConversationHandler.session["topic"] = "global"

    
    @classmethod
    def update_history(cls, conversation):
        if ConversationHandler.session['mode'] == 'search':
            ConversationHandler.session['history'] = [conversation]
        elif ConversationHandler.session['mode'] == 'chat':
            ConversationHandler.session['history'].append(conversation)

    @classmethod
    def process_prompt(cls, user_input, db, gen_llm, prompt=None):
        if user_input[0] == '/':
            if user_input == '/checklist':
                return RAGManager.mode_checklist(ConversationHandler.session['history'], gen_llm)
            elif user_input == '/chat':
                ConversationHandler.session['mode'] = 'chat'
                return 'You are in Chat mode.'
            elif user_input == '/search':
                ConversationHandler.session['mode'] = 'search'
                return 'You are in Search mode.'
            elif user_input == '/exit':
                docs = ConversationHandler.session['document']
                ConversationHandler.session.pop('document')
                return f'Exit from {docs}.'
            elif re.split(r'\s', user_input, 1)[0] == '/doc':
                ConversationHandler.session['document'] = {"file_id": int(re.split(r'\s', user_input, 1)[1])}
                document =re.split(r'\s', user_input, 1)[1]
                return f"You can ask questions on {document}"
        elif user_input[0] == '@':
            if user_input == "@Accounting Standards":
                ConversationHandler.session['topic'] = 'Accounting Standards'
                tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
                return tex
            elif user_input == "@Asset Liability Management":
                ConversationHandler.session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability Management guidelines prescribed by RBI"
                return tex
            elif user_input == "@Financial statements":
                ConversationHandler.session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
                return tex
            elif user_input == "@Credit card":
                ConversationHandler.session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card guidelines prescribed by RBI"
                return tex
            else:
                ConversationHandler.session['topic'] = 'global'
                tex = "Now you can ask questions about any RBI guidelines"
                return tex
            

        else:
            assistant_response = ConversationHandler.process_nonmode_prompt(user_input, db, gen_llm, prompt)
            return assistant_response
        
    @classmethod
    def process_nonmode_prompt(cls, user_input, db, gen_llm, prompt=None ):
        if ConversationHandler.session['mode'] == 'search':
            if 'document' in ConversationHandler.session.keys():
                print('IN Document!!!!!!!!!!!!!!')
                assistant_response = PromptManager.get_response(user_input, db,gen_llm, ref=ConversationHandler.session['document'])
            else:
                print(user_input)
                assistant_response = PromptManager.get_response(user_input, db, gen_llm, prompt=prompt)
            ConversationHandler.update_history((user_input, assistant_response[0]))
        elif ConversationHandler.session['mode'] == 'chat':
            # if 'document' in ConversationHandler.session.keys():
            #     assistant_response = PromptManager.mode_chat(user_input, ConversationHandler.session['history'], cfg.S3_TEMP_FILES+'/'+ConversationHandler.session['document'])
            # else:
            assistant_response = RAGManager.mode_chat(user_input, ConversationHandler.session['history'], db,gen_llm)
            ConversationHandler.update_history((user_input, assistant_response))
        return assistant_response



    @classmethod
    def process_user_details(cls, user_info, token):
        ConversationHandler.session['profile'] = user_info
        ConversationHandler.session['token'] = token

    @classmethod
    def process_chat_details(cls, chatname, chatid):
        ConversationHandler.session['chatname'] = chatname
        ConversationHandler.session['chatid'] = chatid
