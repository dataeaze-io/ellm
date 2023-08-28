# from flask import Flask, request, jsonify
import transformers
import pandas as pd
from torch import cuda, bfloat16
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import os
import json
import config as cfg
from model import get_model, get_tokenizer
from torch import cuda, bfloat16
from langchain.llms import HuggingFacePipeline
import csv

## Libraries for RAG
from langchain import LLMChain
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from langchain.chains.qa_with_sources import load_qa_with_sources_chain
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts.prompt import PromptTemplate
from prompts import rag_template, template, markdown_template, checklist_template

# app = Flask(__name__)
# def allow_cors(response):
#     response.headers['Access-Control-Allow-Origin'] = '*'
#     response.headers['Access-Control-Allow-Headers'] = 'Content-Type'  # Add Content-Type header
#     return response


def initialize_custom_model():
    model = get_model(cfg.MODEL_PATH, cfg.HF_TOKEN)
    tokenizer = get_tokenizer(cfg.MODEL_PATH, cfg.HF_TOKEN)
    hf_pipe = pipeline(
        model=model,
        tokenizer=tokenizer,
        return_full_text=True,  # langchain expects the full text
        task="text-generation",
        # stopping_criteria=stopping_criteria,  # without this model rambles during chat
        temperature=0.01,  # 'randomness' of outputs, 0.0 is the min and 1.0 the max
        max_new_tokens=512,  # mex number of tokens to generate in the output
        repetition_penalty=1.1,  # without this output begins repeating
    )
    llm = HuggingFacePipeline(pipeline=hf_pipe)
    print("model loaded")
    embedding_model = HuggingFaceEmbeddings(model_name=cfg.EMB_MODEL_NAME)
    vectordb = FAISS.load_local(cfg.DB_FAISS_PATH, embedding_model)
    print("embeddings loaded")
    return llm, vectordb


initialize = initialize_custom_model()
llm = initialize[0]
vectordb = initialize[1]
chat_history = []


# @app.route('/get_response', methods=['POST'])
def get_response(user_input, mode="search"):
    # user_input = request.json["user_input"]
    if mode == "chat":
        prompt = PromptTemplate(
            template=rag_template, input_variables=["context", "question"]
        )
        qa = ConversationalRetrievalChain.from_llm(
            llm,
            vectordb.as_retriever(search_kwargs={"k": 5}),
        )
        response = qa({"question": user_input, "chat_history": chat_history})
        chat_history.append((user_input, response["answer"]))
        return response["answer"]
    if mode == "search":
        prompt = PromptTemplate(
            template=rag_template, input_variables=["context", "question"]
        )
        rag_bot = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=vectordb.as_retriever(search_kwargs={"k": 5}),
            return_source_documents=cfg.RETURN_SOURCE_DOCUMENTS,
            chain_type_kwargs={"prompt": prompt},
        )
        response = rag_bot(user_input)
        dic = {
            "assistant": response["result"],
            # "doc_name": response["source_documents"][0]["source"],
            # "page_no": response["source_documents"][0]["page"],
        }
        return dic["assistant"]

    if mode == "markdown":
        prompt = PromptTemplate(template=markdown_template, input_variables=["text"])
        llm_chain = LLMChain(prompt=prompt, llm=llm)
        return llm_chain.predict(text=user_input)

    if mode == "checklist":
        prompt = PromptTemplate(template=checklist_template, input_variables=["text"])
        llm_chain = LLMChain(prompt=prompt, llm=llm)
        return llm_chain.predict(text=user_input)

    # # Generate assistant's response using the custom model and pipeline
    # assistant_response = bot({"query": user_input})
    # print(assistant_response["result"])``
    # doc_name = os.path.basename(
    #     assistant_response["source_documents"][0].metadata["source"]
    # )
    # page_no = assistant_response["source_documents"][0].metadata["page"]
    # # return jsonify(
    # #     {
    # #         "asstresponse": assistant_response["result"],
    # #         "doc_name": doc_name,
    # #         "page_no": page_no,
    # #     }
    # # )
    # return assistant_response


from rich.prompt import Prompt

# name = Prompt.ask("Enter your name", choices=["Paul", "Jessica", "Duncan"], default="Paul")
from rich.markdown import Markdown
from rich.console import Console
from rich.markdown import Markdown
from rich import print

# print("[bold red]alert![/bold red] Something happened")


if __name__ == "__main__":
    # app.run(debug=True)
    # while True:
    #     user_input = Prompt.ask("Please input your query\n", default="What are the safeguards that banks should take for preventing misuse of lost/stolen cards?")
    #     if user_input.lower() == "exit":
    #         break
    #     user_mode = Prompt.ask("Mode\n", choices=["search", "markdown", "checklist"], default="search")
    #     response = get_response(user_input, mode=user_mode)
    #     if user_mode == 'search':
    #         print(response)
    #     else:
    #         console = Console()
    #         md = Markdown(response)
    #         console.print(md)

    while True:
        user_mode = Prompt.ask(
            "Please select a mode to interact with me",
            choices=["search", "chat", "exit"],
            default="search",
        )
        if user_mode == "exit":
            break
        elif user_mode == "search":
            print("[bold green]Entering search mode[/bold green]")
            while True:
                user_input = Prompt.ask(
                    "Please input the query you want to search",
                    default="What are the safeguards that banks should take for preventing misuse of lost/stolen cards?",
                )
                if user_input.lower() == "exit":
                    print("Exiting the search mode")
                    break
                elif user_input.lower() == "/checklist":
                    response = get_response(last, mode="checklist")
                    print(response)
                    print(
                        "[bold red]You are in search mode. Please type exit to exit[/bold red]"
                    )
                else:
                    response = get_response(user_input, mode=user_mode)
                    print(response)
                    last = response
                    print(
                        "[bold red]You are in search mode. Please type exit to exit[/bold red]"
                    )
        else:
            while True:
                user_input = Prompt.ask(
                    "Please input your query\n",
                    default="What are the safeguards that banks should take for preventing misuse of lost/stolen cards?",
                )
                if user_input.lower() == "exit":
                    chat_history = []
                    break
                else:
                    response = get_response(user_input, mode="chat")
                    print(response)
                    print("Continuing chat mode")
