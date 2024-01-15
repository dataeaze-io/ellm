from langchain.document_loaders import PyMuPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
import os
from langchain.vectorstores import FAISS
from langchain import LLMChain
from langchain.prompts.prompt import PromptTemplate

from app.config.prompt import RAG_TEMPLATE, Action_resolution_extraction

from langchain.prompts.prompt import PromptTemplate
from app.config.prompt import CHECKLIST_TEMPLATE
from langchain.chains import ConversationalRetrievalChain


import app.config.config as cfg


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
        print(response['text'])
        return(response['text'])
    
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
        llm = gen_llm.llm 

        qa = ConversationalRetrievalChain.from_llm(
            llm, db.as_retriever(
                search_kwargs={"k": 5}, return_source_documents=True
            ),
        )
        result = qa({"question": user_input, "chat_history": history})
        print(history)
        return result["answer"]
    

    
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
    




