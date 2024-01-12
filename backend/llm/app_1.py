from app.functional_blocks.conversation_handler import ConversationHandler
from app.core.vector_creator import VectorCreator
from app.non_functional_block.chat_history.llm_core_chat_history_manager_handler import ChatHistoryHandler
from app.functional_blocks.prompt_wrapper import PromptWrapper
from app.functional_blocks.prompt_manager import PromptManager
from app.functional_blocks.search_similar_handler import SearchSimilarHandler

pr = PromptWrapper()
from flask import Flask, request, jsonify

ss = SearchSimilarHandler()

app = Flask(
    __name__
)

from app.core.vector_db_handler import VectorDBHandler
from app.core.vector_creator import VectorCreator
from app.functional_blocks.prompt_manager import PromptManager

chat = ConversationHandler()
vc = VectorCreator()
db = VectorDBHandler(vc.emb_model)
#---------------backend api----------------------------

@app.route("/dz/assistant/rag_prompt", methods=["POST"])
def rag_prompt():
    query = request.json["query"]
    document_ids = request.json["document_ids"]
    topic_names = request.json["topic_names"]
    assistant_response = pr.rag_prompt_wrapper(query, topic_names, document_ids)
    return assistant_response

@app.route("/dz/assistant/conversation/converse", methods=["POST"])
def converse():
    query = request.json["query"]
    assistant_response = pr.prompt_manager_wrapper(query)
    return assistant_response

@app.route("/dz/assistant/similarity/search_similar", methods=["POST"])
def search_similar():
    document_id = request.json["document_id"]
    response = SearchSimilarHandler.retrieve_document(document_id)
    return jsonify(response)

@app.route("/dz/assistant/similarity/search_similar_upload_doc", methods=["POST"])
def search_similar_upload_doc():
    document_id = request.json["document_ids"]
    document_name = request.json["document_name"]
    ss.Upload_document_for_similarity_search(document_id, document_name)
    response = SearchSimilarHandler.retrieve_document(document_name)

    return jsonify(response)


if __name__ == '__main__':
    app.run(debug=True, port =5000)












