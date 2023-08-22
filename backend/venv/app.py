from flask import Flask, request, jsonify
import transformers
from torch import cuda, bfloat16
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import os
import transformers
import config as cfg
from model import get_model, get_tokenizer
from torch import cuda, bfloat16
from langchain.llms import HuggingFacePipeline

## Libraries for RAG
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from prompts import PROMPT_RAG

app = Flask(__name__)
def initialize_custom_model():
        model = get_model(cfg.MODEL_PATH, cfg.HF_TOKEN)
        tokenizer = get_tokenizer(cfg.MODEL_PATH, cfg.HF_TOKEN)
        hf_pipe = pipeline(
                        model=model,
                                tokenizer=tokenizer,
                                        return_full_text=True,  # langchain expects the full text
                                                task="text-generation",
                                                        # stopping_criteria=stopping_criteria,  # without this model rambles during chat
                                                                temperature=0.0,  # 'randomness' of outputs, 0.0 is the min and 1.0 the max
                                                                        max_new_tokens=512,  # mex number of tokens to generate in the output
                                                                                repetition_penalty=1.1,  # without this output begins repeating
                                                                                    )
        llm = HuggingFacePipeline(pipeline=hf_pipe)
        print("model loaded")
        embeddings = HuggingFaceEmbeddings(model_name=cfg.EMB_MODEL_NAME)
        vectordb = FAISS.load_local(cfg.DB_FAISS_PATH, embeddings)
        print("embeddings loaded")

        prompt = PROMPT_RAG
        rag_bot = RetrievalQA.from_chain_type(
                        llm=llm,
                                chain_type="stuff",
                                        retriever=vectordb.as_retriever(search_kwargs={"k": cfg.VECTOR_COUNT}),
                                                return_source_documents=cfg.RETURN_SOURCE_DOCUMENTS,
                                                        chain_type_kwargs={"prompt": prompt},
                                                            )
        return rag_bot
bot = initialize_custom_model()
                   


@app.route('/get_response', methods=['POST'])
def get_response():
    user_input = request.json['user_input']

    # Generate assistant's response using the custom model and pipeline
    assistant_response = bot({"query": user_input})
    print(assistant_response["result"])
    doc_name = os.path.basename(assistant_response["source_documents"][0].metadata["source"])
    page_no = assistant_response["source_documents"][0].metadata["page"]

    return jsonify({
            'asstresponse': assistant_response["result"],
                'doc_name': doc_name,
                    'page_no': page_no
                      })

if __name__ == '__main__':
    app.run(debug=True)
