# from flask import Flask, redirect, url_for, session, jsonify, request
# from app.functional_blocks.conversation_handler import ConversationHandler

# from app.core.vector_db_handler import VectorDBHandler
# from app.core.vector_creator import VectorCreator
# from app.functional_blocks.prompt_manager import PromptManager
# from app.core.llm_generator import LLMGenerator

# gen_llm = LLMGenerator()
# vc = VectorCreator()
# db = VectorDBHandler(vc.emb_model)

# vector_db = db.vector_db
# vector_db_acc = db.vector_db_acc
# vector_db_cre = db.vector_db_cre
# vector_db_alm = db.vector_db_alm

# class PromptWrapper:

#     @classmethod
#     def get_topic(cls, topic=None):
#         if topic is not None:
#             if topic == 'global':
#                 vector_db_handler = vector_db
#             elif topic == 'Accounting Standards':
#                 vector_db_handler = vector_db_acc
#             elif topic == "Credit card":
#                 vector_db_handler = vector_db_cre
#             elif topic == "Asset Liability Management":
#                 vector_db_handler = vector_db_alm
#         else:
#             if ConversationHandler.session['topic'] == 'global':
#                 vector_db_handler = vector_db
#             elif ConversationHandler.session['topic'] == "Accounting Standards":
#                 vector_db_handler = vector_db_acc
#             elif ConversationHandler.session['topic'] == "Credit card":
#                 vector_db_handler = vector_db_cre
#             elif ConversationHandler.session['topic'] == "Asset Liability Management":
#                 vector_db_handler = vector_db_alm
#         return vector_db_handler
    
#     @classmethod
#     def response_jsonify(cls, assistant_response):
#         if len(assistant_response) == 5:
#             a = jsonify({
#                         "asstresponse": assistant_response[0],
#                         "pdf_link": assistant_response[2],
#                         "pdf_name": assistant_response[4],
#                         "page_num": assistant_response[3],
#                         "distance": assistant_response[1],
#                         })

#         else:
#             a = jsonify({"asstresponse": assistant_response})

#         return a
    
#     def rag_prompt_wrapper(self, query, topic=None, document_ids=None):
#         vector_db_handler = PromptWrapper.get_topic(topic)
#         assistant_response = PromptManager.get_response(query, vector_db_handler,gen_llm, ref= document_ids)
#         assistant_response = PromptWrapper.response_jsonify(assistant_response)
#         return(assistant_response)


#     def prompt_manager_wrapper(self, user_input):
#         vector_db_handler = PromptWrapper.get_topic()

#         assistant_response = ConversationHandler.process_prompt(user_input, vector_db_handler, gen_llm)
#         print(assistant_response)
#         assistant_response = PromptWrapper.response_jsonify(assistant_response)
#         return(assistant_response)
