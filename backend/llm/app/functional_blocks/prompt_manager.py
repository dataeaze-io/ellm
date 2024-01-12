from app.core.rag_response_handler import RAGResponseHandler
from app.core.rag_manager import RAGManager

from langchain.vectorstores import FAISS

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

class PromptManager:

    @classmethod
    def get_response(cls, question,emb_model,gen_llm, ref= None, prompt=None):
        retrieve = RAGManager.retrieve_similar_chunks(question,emb_model, ref=ref)
        # print(retrieve)
        if len(retrieve) == 0:
            return f"No context regarding {question}."
        citation = RAGResponseHandler.create_reference_citations(retrieve)
        text = ''
        for i in citation[0]:
            text = text+i
        response = RAGManager.generate_response(text, question, gen_llm, prompt)
        return response,citation[1], citation[2], citation[3], citation[4]
    
    # @classmethod
    # def get_doc_response(cls, question, documents):
    #     doc_vec = RAGManager.get_doc_db(documents)
    #     retrieve = RAGManager.retrieve_chunks(question, db=doc_vec)
    #     citation = RAGResponseHandler.create_reference_citations(retrieve)
    #     text = ''
    #     for i in citation[0]:
    #         text = text+i
    #     response = RAGManager.generate_response(text, question)
    #     return response,citation[1], citation[2], citation[3], citation[4]
    
    @classmethod
    def mode_checklist(cls, history,gen_llm, *args, **kwargs):
        llm = gen_llm.llm #LLMGenerator.initialise_generator()
        prompt = PromptTemplate(template=CHECKLIST_TEMPLATE, input_variables=["text"])
        llm_chain = LLMChain(prompt=prompt, llm=llm)
        try:
            res = llm_chain.predict(text=history[-1][1])
            return res
        except Exception as e: 
            print(e)
            return "Sorry you have nothing to convert to checklist"
        
    @classmethod
    def mode_chat(cls, user_input, history, db,gen_llm, documents=None):
        llm = gen_llm.llm #LLMGenerator.initialise_generator()
        # if documents == None:
        #     db = FAISS.load_local(cfg.VECTOR_DB, emb_model)
        # else:
        #     db = RAGManager.get_doc_db(documents)
        qa = ConversationalRetrievalChain.from_llm(
            llm, db.as_retriever(
                search_kwargs={"k": 5}, return_source_documents=True
            ),
        )
        result = qa({"question": user_input, "chat_history": history})
        print(history)
        # history.append((user_input, result["answer"]))
        return result["answer"]
        


