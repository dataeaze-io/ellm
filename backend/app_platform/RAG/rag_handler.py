# from app_platform.retrieve.retrieve import DZAbstractRetrieve
# from app_platform.dz_vectordb import DzVectorDatabase
# from app_platform.generate.generate import DZAbstractGenerate
from utils.prompt import RAG_TEMPLATE, CHAT_TEMPLATE

class DZRAGHandler():
    def __init__(self, vector_db, generator) -> None:
        self.vector_db = vector_db
        self.generator = generator

    def search_response(self,**kwargs):
        question = kwargs["question"]
        retrieve_no_chunks = kwargs['RETRIEVE_NO_CHUNKS']
        docs = self.vector_db.query_similarity_search_with_score(query = question, k=retrieve_no_chunks)
        ret_response = [dict(i[0]) for i in docs]
        texts = [i["page_content"] for i in ret_response]
        context = "\n".join(texts)
        user_input = RAG_TEMPLATE.format(context=context, question=question)
        response=self.generator.generate_response(user_input)
        return docs, response
    
    def chat_response(self,**kwargs):
        question = kwargs["question"]
        history = kwargs["history"]
        retrieve_no_chunks = kwargs['RETRIEVE_NO_CHUNKS']
        docs = self.vector_db.query_similarity_search_with_score(query = question, k=retrieve_no_chunks)
        ret_response = [dict(i[0]) for i in docs]
        texts = [i["page_content"] for i in ret_response]
        context = "\n".join(texts)
        user_input = CHAT_TEMPLATE.format(context=context, question=question, chat_history= history)
        response=self.generator.generate_response(user_input)
        return response