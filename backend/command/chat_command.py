

from command.command import DZCommand
from langchain.chains import ConversationalRetrievalChain


class DZChatCommand(DZCommand):

    def run(self, **kwargs):
        llm = kwargs["gen_llm"].llm 
        user_input = kwargs["user_input"]
        history = kwargs["history"]
        vector_db = kwargs["vector_db"]
        qa = ConversationalRetrievalChain.from_llm(
            llm, vector_db.as_retriever(
                search_kwargs={"k": 5}, return_source_documents=True
            ),
        )
        result = qa({"question": user_input, "chat_history": history})
        return result["answer"]