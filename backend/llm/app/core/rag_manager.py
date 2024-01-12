from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
import os
from langchain.vectorstores import FAISS
from langchain import LLMChain
from langchain.prompts.prompt import PromptTemplate
import math
#local import
import app.config.config as cfg
# from app.core.vector_creator import VectorCreator
from app.core.vector_db_handler import VectorDBHandler
from app.core.llm_generator import LLMGenerator
from app.config.prompt import RAG_TEMPLATE, Action_resolution_extraction
from app.config.prompt import RFP_PROMPT
from app.config.prompt import Similarticket_Prompt_Reference_Documents
from app.core.vector_creator import VectorCreator


class RAGManager:

    @classmethod
    def retrieve_similar_chunks(cls, question, db, ref = None):
        if ref == None:
            print('*******************************')
            docs_and_scores = db.similarity_search_with_score(question)
        else:
            # ref = {'file_id': ref}
            print(ref)
            docs_and_scores = db.similarity_search_with_score(question, filter= ref, k=4, fetch_k=1500)
            print(len(docs_and_scores))

        return(docs_and_scores)

    @classmethod
    def generate_response(cls, context, question,gen_llm, prompt = None):
        if prompt is None:
            prompt = RAG_TEMPLATE
        llm = gen_llm.llm 
        llm_chain = LLMChain(llm=llm, prompt=PromptTemplate.from_template(prompt))  
        response=llm_chain(inputs={"context": context, "question": question})
        return(response['text'])
    
    @classmethod
    def generate_response_on_context(cls, context, gen_llm, prompt=None):
        if prompt is None:
            prompt = Action_resolution_extraction
        llm = gen_llm.llm 
        llm_chain = LLMChain(llm=llm, prompt=PromptTemplate.from_template(prompt))  
        response=llm_chain(inputs={"context": context})
        return(response['text'])

    
    # @classmethod
    # def get_doc_db(cls,documents):
    #     if os.path.isdir(documents):
    #         print(f"{documents} is a directory.")
    #         chunks = VectorCreator.directory_splitter(documents)
    #     elif os.path.isfile(documents) and documents.lower().endswith('.pdf'):
    #         print(f"{documents} is a PDF file.")
    #         chunks = VectorCreator.pdf_splitter(documents)
    #     else:
    #         print(f"{documents} is neither a directory nor a PDF file.")
        
    #     doc_vec = VectorCreator.create_embedding(chunks)
    #     return doc_vec
    




