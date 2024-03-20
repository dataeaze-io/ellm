from app_platform.RAG.rag_handler import DZAbstractRAG
from langchain.chains import ConversationalRetrievalChain
from app_platform.retrieve.retrieve import DZAbstractRetrieve
from app_platform.generate.generate import DZAbstractGenerate
from utils.prompt import CHAT_TEMPLATE

class DZLangchainChatRAG(DZAbstractRAG):

    def rag_handler(self, vector_db, chat_history, question: str, generator: DZAbstractGenerate,retriever: DZAbstractRetrieve=None):
        llm = generator.llm
        question = question
        history = chat_history
        vector_db = vector_db
        qa = ConversationalRetrievalChain.from_llm(
            llm, vector_db.retrieve(k=5),
        )
        result = qa({"question": question, "chat_history": history})
        return result["answer"]
        # ret_res = retriever.retrieve(question)
        # ret_response = [dict(i) for i in ret_res[0]]
        # texts = [i["page_content"] for i in ret_response]
        # context = "\n".join(texts)




        # docs_and_scores = retriever.retrieve_chunks(question=question, vector_db=vector_db)
        # context= ""
        # for i,D in docs_and_scores:
        #     i = dict(i)
        #     context += i['page_content']

        # user_input = CHAT_TEMPLATE.format(question=question, context=context, chat_history=chat_history)
        # response = generator.generate_response(user_input)   
        # return response








