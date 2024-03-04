class DZRAGHandler():
    def __init__(self, cfg, vector_db, generator) -> None:
        self.cfg = cfg
        self.vector_db = vector_db
        self.generator = generator

    def search_response(self,**kwargs):
        try:
            question = kwargs["question"]
            retrieve_no_chunks = kwargs['RETRIEVE_NO_CHUNKS']
            docs = self.vector_db.query_similarity_search_with_score(query = question, k=retrieve_no_chunks)
            ret_response = [dict(i[0]) for i in docs]
            texts = [i["page_content"] for i in ret_response]
            context = "\n".join(texts)
            user_input = str(self.cfg['TEMPLATES']['RAG_TEMPLATE']).format(context=context, question=question)
            response=self.generator.generate_response(user_input)
            return docs, response
        except Exception as e:
            return None, f"An error occurred in search_response: {e}"
    
    def chat_response(self,**kwargs):
        try:
            question = kwargs["question"]
            history = kwargs["history"]
            retrieve_no_chunks = kwargs['RETRIEVE_NO_CHUNKS']
            docs = self.vector_db.query_similarity_search_with_score(query = question, k=retrieve_no_chunks)
            ret_response = [dict(i[0]) for i in docs]
            texts = [i["page_content"] for i in ret_response]
            context = "\n".join(texts)
            user_input = self.cfg['TEMPLATES']['CHAT_TEMPLATE'].format(context=context, question=question, chat_history= history)
            response=self.generator.generate_response(user_input)
            return response
        except Exception as e:
            return f"An error occurred in chat_response: {e}"
