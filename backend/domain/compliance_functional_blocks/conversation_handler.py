# from langchain.prompts.prompt import PromptTemplate
# from core.llm_generator import DZLLMGenerator
# from config.prompt import CHECKLIST_TEMPLATE
# from langchain import LLMChain
# from langchain.chains import ConversationalRetrievalChain
# from core.vector_creator import DZVectorCreator
# from langchain.vectorstores import FAISS
# import re
# import pandas as pd

# import config.config as cfg
# from utils.functional_blocks.prompt_manager import DZPromptManager
# from command.chat_command import DZChatCommand
# from command.checklist_command import DZChecklistCommand
# from command.search_command import DZSearchCommand
# from command.changes_command import DZChangesCommand
# from command.compliance_command import DZComplianceCommand
# from command.reference_command import DZReferenceCommand
# from command.action_command import DZActionCommand
# from command.help_command import DZHelpCommand
# from command.new_command import DZNewCommand
# from command.info_command import DZInfoCommand


# chat_command = DZChatCommand()
# search_command = DZSearchCommand()
# checklist_command = DZChecklistCommand()
# changes_command = DZChangesCommand()
# compliance_command = DZComplianceCommand()
# reference_command = DZReferenceCommand()
# action_command = DZActionCommand()
# help_command = DZHelpCommand()
# new_command = DZNewCommand()
# info_command = DZInfoCommand()

# csv_file = pd.read_csv(cfg.CSV_PATH)


class DZConversationHandler:
    
    def __init__(self,session) -> None:
        if "history" not in session.keys():
            print("initialized history")
            session["history"] = []
        if "mode" not in session.keys():
            session["mode"] = "search"
        if "topic" not in session.keys():
            session["topic"] = "global"

    
    def update_history(self, conversation,session):
        if session['mode'] == 'search':
            session['history'] = [conversation]
        elif session['mode'] == 'chat':
            session['history'].append(conversation)

    def process_prompt(self, user_input, db, gen_llm, session,prompt=None, highlight = 1):
        if user_input[0] == '/':
            if user_input == '/checklist':
                pass
                # return checklist_command.run(history = session['history'], gen_llm = gen_llm)
            elif user_input == '/chat':
                session['mode'] = 'chat'
                return 'You are in Chat mode.'
            elif user_input == '/search':
                session['mode'] = 'search'
                return 'You are in Search mode.'
            elif user_input == '/changes':
                # response = changes_command.run(context = session.get('context_document'))
                # return response
                pass
            elif user_input == '/references':
                # response = reference_command.run(context = session.get('context_document'))
                # return response
                pass
            elif user_input == '/action':
                # response = action_command.run(metadata_df = pd.read_csv(cfg.CSV_PATH), context = session.get('context_document'))
                # return response
                pass
            elif user_input == '/compliance':
                # response = compliance_command.run(metadata_df = pd.read_csv(cfg.CSV_PATH))
                # return response
                pass
            elif user_input == '/help':
                # response = help_command.run()
                # return response
                pass
            elif user_input == '/new':
                # response = new_command.run(session = session)
                # return response
                pass
            elif user_input == '/info':
                pass
                # response = info_command.run()
                # return response
            # elif user_input == '/exit':
            #     docs = session['document']
            #     session.pop('document')
            #     return f'Exit from {docs}.'
            # elif re.split(r'\s', user_input, 1)[0] == '/doc':
            #     session['document'] = {"file_id": int(re.split(r'\s', user_input, 1)[1])}
            #     document =re.split(r'\s', user_input, 1)[1]
            #     return f"You can ask questions on {document}"
        elif user_input[0] == '@':
            if user_input == "@Accounting Standards":
                session['topic'] = 'Accounting Standards'
                tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
                return tex
            elif user_input == "@Asset Liability Management":
                session["topic"] = "Asset Liability Management"
                tex = "Now you can ask your query about Asset Liability Management guidelines prescribed by RBI"
                return tex
            elif user_input == "@Financial statements":
                session["topic"] = "Financial statements"
                tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
                return tex
            elif user_input == "@Credit card":
                session["topic"] = "Credit card"
                tex = "Now you can ask your query about Credit card guidelines prescribed by RBI"
                return tex
            else:
                session['topic'] = 'global'
                tex = "Now you can ask questions about any RBI guidelines"
                return tex
            

        else:
            assistant_response = self.process_nonmode_prompt(user_input, db, gen_llm,session, prompt, highlight=highlight)
            return assistant_response
        
    def process_nonmode_prompt(self, user_input, db, gen_llm, session,prompt=None, highlight=1):
        if session['mode'] == 'search':
            # if 'document' in session:
            #     assistant_response = DZPromptManager.get_response(user_input, db,gen_llm, ref=session['document'])
            # else:
            assistant_response = DZPromptManager.get_response(user_input, db, gen_llm, prompt=prompt, highlight=highlight)
            self.update_history((user_input, assistant_response[0]),session)
        elif session['mode'] == 'chat':
            pass
            # assistant_response = chat_command.run(user_input = user_input, history = session['history'], vector_db = db,gen_llm =gen_llm)
            # self.update_history((user_input, assistant_response),session)
            # print("assistan tresponse",assistant_response)
        return assistant_response



    @classmethod
    def process_user_details(cls, user_info, token,session):
        session['profile'] = user_info
        session['token'] = token

    @classmethod
    def process_chat_details(cls, chatname, chatid,session):
        session['chatname'] = chatname
        session['chatid'] = chatid