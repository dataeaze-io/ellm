import math
# import sys
import os
import pandas as pd
import time
import json
# import torch
import shutil
import csv
# import pathlib
# import rich
import uuid
import fitz
from rich import print
from flask import Flask, redirect, url_for, session, jsonify, request
from flask_session import Session
# from datetime import timedelta, datetime
# import requests

# Neo4J import
from neo4j import GraphDatabase

# Local imports
import config as cfg
# from model import get_model, get_tokenizer, get_llm
from model import get_llm
# from retriever import Retriever, vectordb, global_retriever, accounting_retriever, creditcard_retriever, asset_retriever, fin_retriever
from retriever import vectordb, global_retriever, accounting_retriever, creditcard_retriever, asset_retriever, fin_retriever
# from prompts import rag_template, template, markdown_template, checklist_template, help_message
from prompts import rag_template, checklist_template, help_message

# Langchain imports
from langchain import LLMChain
# from langchain.chains import RetrievalQA, SequentialChain
# from langchain.embeddings import HuggingFaceEmbeddings
# from langchain.vectorstores import FAISS
# from langchain.chains.qa_with_sources import load_qa_with_sources_chain
from langchain.chains import ConversationalRetrievalChain
# from langchain.memory import ConversationBufferMemory
from langchain.prompts.prompt import PromptTemplate
# from langchain.llms import VLLM
# from langchain.llms import HuggingFaceTextGenInference
# from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
# from langchain.chat_models import ChatOpenAI
# from langchain.llms import VLLMOpenAI


# decorator for routes that should be accessible only by logged in users
from auth_decorator import login_required
from authlib.integrations.flask_client import OAuth
from werkzeug.middleware.proxy_fix import ProxyFix


app = Flask(__name__, static_folder="/home/atharvainamdar/bankereaze/frontend/build", static_url_path="/")
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
app.secret_key = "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k8B"
oauth = OAuth(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response

# Loading Neo4J driver
neo4j_driver = GraphDatabase.driver(cfg.NEO4J_URI, auth=(cfg.NEO4J_USERNAME, cfg.NEO4J_PASSWORD))

# Reading metadata file for action plan
csv_file = pd.read_csv(cfg.CSV_PATH)

# Loading LLM 
llm = get_llm()
llm_chain = LLMChain(llm=llm, prompt=PromptTemplate.from_template(rag_template))
qa = ConversationalRetrievalChain.from_llm(llm,
                                           vectordb.as_retriever(
                                               search_kwargs={"k": 5},
                                               return_source_documents=cfg.RETURN_SOURCE_DOCUMENTS
                                               ),
                                               )
print("llm " + cfg.MODEL_API + "::" + cfg.MODEL_PATH + " " + "loaded")

# Loading document name to id mapping
with open("doc_links.json", mode="r") as f:
    doc_links = f.readlines()[1:-2]
    doc_links = [eval(eval(i)[0]) for i in doc_links]
print("Document mapping loaded")
print("Bot is ready")

# Documents folder
pdf_folder_path = cfg.PDF_PATH

#---------------- API routes -----------------
@app.route('/update-session', methods=['POST'])
def update_session():
    data = request.json
    session['context_document'] = data.get('circularName')
    print(data.get('circularName'))
    return jsonify(message='Session variable set')

@app.route('/chat')
# @login_required
def chat_display():
            
            return app.send_static_file('index.html')

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route("/get_response", methods=["GET", "POST"])
def get_response():
    session.permanent = True
    if "history" not in session.keys():
        print("initialized history")
        session["history"] = []
    elif len(session["history"]) > 2:
        print(len(session["history"]))
        b = session["history"]
        session["history"] = b[1:]
    else:
        pass

    if "mode" not in session.keys():
        session["mode"] = "search"

    if "topic" not in session.keys():
        session["topic"] = "global"

    user_input = request.json["user_input"]

    assistant_response = switch_mode_and_respond(
        user_input, session["mode"], session["history"]
    )
    
    if len(assistant_response) == 7:
        a = jsonify(
            {
                "circular_list" : assistant_response[0],
                "date_list" : assistant_response[1],
                "title_list" : assistant_response[2], 
                "deadline_list" : assistant_response[3],
                "status_list" : assistant_response[4],
                "recipient_list": assistant_response[5],
                "sender_list" : assistant_response[6]
            }
        )
        return a
    
    # if len(assistant_response) == 3:
    #     a = jsonify(
    #         {
    #             "circular_list" : assistant_response[0],
    #             "date_list" : assistant_response[1],
    #             "title_list" : assistant_response[2]                
    #         }
    #     )
    #     return a

    if len(assistant_response) == 3:
        a = jsonify(
            {
                "action": assistant_response[0],
                "prevdeadline": assistant_response[1],
                "newdeadline": assistant_response[2]
            }
        )
        return a
    
    if len(assistant_response) == 5:
        a = jsonify(
            {
                "asstresponse": assistant_response[0],
                "pdf_link": assistant_response[1],
                "pdf_name": assistant_response[2],
                "page_num": assistant_response[3],
                "distance": assistant_response[4]
            }
        )
        b = {"query": user_input,
             "asstresponse": assistant_response[0],
             "mode": session['mode'],
             "docs": {'doc_names': session['doc_names_temp'],
                      'page_nums':session['page_nums'],
                      'texts': session["texts"]},
            "model": cfg.MODEL_API + "::" + cfg.MODEL_PATH,
            "topic": session['topic']
             }
        # with open('/home/atharvainamdar/bankereaze/backend/venv/responses.txt', mode = 'a') as f:
        #     b = json.dumps(b)
        #     f.write(b + "\n")
        return a
    else:
        a = jsonify({"asstresponse": assistant_response})
        b = {"query": user_input,
             "asstresponse": assistant_response,
             "mode": session['mode'],
             "model": cfg.MODEL_API + "::" + cfg.MODEL_PATH,
             "topic": session['topic']
             }
        # with open('/home/atharvainamdar/bankereaze/backend/venv/responses.txt', mode = 'a') as f:
        #     b = json.dumps(b)
        #     f.write(b + "\n")
        return a

def switch_mode_and_respond(user_input, mode, history):

    if mode == user_input[1:]:
        res = f"You are already in {mode} mode"
        return res

    elif user_input == "/chat":
        res = "Now you are in chat mode"
        session["mode"] = "chat"
        return res

    elif user_input == "/search":
        res = """You are in search mode"""
        session["mode"] = "search"
        return res

    elif user_input == "/checklist":
        res = mode_checklist(history)
        return res

    elif user_input == "/compliance":
        res = mode_compliance(csv_file)
        return res
    
    # elif user_input == "/search_number":
    #     res = mode_search_number(document)
    #     return res

    # elif user_input == "/search_title":
    #     res = search_title(document)
    #     return res
    
    # elif user_input == "/search_date":
    #     res = search_date(document)
    #     return res    

    # elif user_input == "/relevance":
    #     provided_context = session.get('context_document', None)
    #     res = mode_relevance(provided_context)
    #     return res     

    elif user_input == "/action":
        provided_context = session.get('context_document', None)
        res = mode_action_plan(provided_context, csv_file)
        return res        
    
    elif user_input == "/references":

        provided_context = session.get('context_document', None)
        res = mode_references(provided_context)
        return res
        
    
    elif user_input == "/changes":
        
        provided_context = session.get('context_document', None)
        res = mode_changes(provided_context)
        return res


    elif user_input == "/new":
        session["history"] = []
        print("cleared history")
        session["mode"] = "search"
        print("Switched to search mode")
        session["topic"] = "global"
        print("topic mode set to global")
        return "You have started a new chat with search mode"

    elif user_input == "/help":
        return help_message

    elif user_input == "@Accounting Standards":
        session["topic"] = "Accounting Standards"
        tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
        return tex

    elif user_input == "@Asset Liability Management":
        session["topic"] = "Asset Liability Management"
        tex = "Now you can ask your query about Asset Liability Management guidelines prescribed by RBI"
        return tex

    elif user_input == "@Financial statements":
        session["topic"] = "Financial statements"
        tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
        return tex

    elif user_input == "@Credit card":
        session["topic"] = "Credit card"
        tex = (
            "Now you can ask your query about Credit card guidelines prescribed by RBI"
        )
        return tex
    elif user_input == "@global":
        session["topic"] = "global"
        tex = (
            "Now you can ask questions about any RBI guidelines"
        )
        return tex
    else:
        res = eval("mode_" + mode)(user_input, history)
        return res

# --------------- Chat mode --------------------------

def mode_chat(user_input, history, *args, **kwargs):
    result = qa({"question": user_input, "chat_history": history})
    session["history"].append((user_input, result["answer"]))
    return result["answer"]

# --------------- Search mode --------------------------

def mode_search(user_input, history, *args, **kwargs):

    # --------- Retrieval -------------

    if session["topic"] == "Accounting Standards":
        ret = accounting_retriever
    elif session["topic"] == "Credit card":
        ret = creditcard_retriever
    elif session["topic"] == "Asset Liability Management":
        ret = asset_retriever
    elif session["topic"] == "Financial statements":
        ret = fin_retriever
    else:
        ret = global_retriever

    ret_start = time.perf_counter()
    ret_res = ret.retrieve(user_input)
    session["distances"] = ["{:.0%}".format(1 / math.exp(i)) for i in ret_res[1][0]]
    print(f'These are the distances{ret_res[1][0]}')
    session["ret_response"] = [dict(i) for i in ret_res[0]]
    ret_end = time.perf_counter()
    ret_total_time = ret_end - ret_start
    print(f"Total time for retrieval is {ret_total_time}")

    session['texts'] = [i["page_content"] for i in session["ret_response"]]
    session["context"] = "\n".join(session['texts'])
    session["page_nums"] = [i["metadata"]["page_num"] + 1  for i in session["ret_response"]]
    session["doc_names_temp"] = [i["metadata"]["doc_name"] for i in session["ret_response"]]
    session["doc_paths"] = [os.path.join(pdf_folder_path, i + ".pdf") for i in session["doc_names_temp"]]
    session["doc_names"] = [doc_links[int(i)]["doc_name"] for i in session["doc_names_temp"]]

    # --------- Generation -------------

    llm_start = time.perf_counter()
    session["llm_response"] = llm_chain(inputs={"context": session["context"],
                                                "question": user_input}
                                                )
    llm_end = time.perf_counter()
    llm_total = llm_end - llm_start
    print(f"Total time for generation is {llm_total}")

    session["history"] = [(user_input, session["llm_response"]["text"])]
    if session["topic"] == "global":
        save_paths = [f"/home/atharvainamdar/bankereaze/backend/venv/tmp/{i}.pdf" for i in session['doc_names_temp']]
        # save_path = f"/home/atharvainamdar/bankereaze/backend/venv/tmp/{session['doc_names_temp'][0]}.pdf"
        for i, j in zip(session['doc_paths'], save_paths):
            shutil.copyfile(i, j)
        # shutil.copyfile(session['doc_paths'][0], save_path)
        session['pdf_url'] = [f"http://34.121.205.19:8000/tmp/{i}.pdf#page={j}" for i,j in zip(session['doc_names_temp'], session['page_nums'])]
        # return (session["llm_response"]["text"],
        #         f"http://bankereaze.chat:8000/tmp/{session['doc_names_temp'][0]}.pdf#page={session['page_nums'][0]}",
        #         session["doc_names"],
        #         session["page_nums"],
        #         session["distances"]
        #         )
        print((session["llm_response"]["text"],
                session['pdf_url'],
                session["doc_names"],
                session["page_nums"],
                session["distances"]
                ))
        return (session["llm_response"]["text"],
                session['pdf_url'],
                session["doc_names"],
                session["page_nums"],
                session["distances"]
                )
    else:
        # session["input_pdf_name"] = session["doc_paths"][0]
        # session["output_pdf_filename"] = f"output_{str(uuid.uuid4())}.pdf"
        # tmp_folder = "/home/atharvainamdar/bankereaze/backend/venv/tmp"
        # session["pdf_url"] = f"http://bankereaze.chat:8000/tmp/{session['output_pdf_filename']}#page={session['page_nums'][0]}"
        # session["pdf_path"] = os.path.join(tmp_folder, session["output_pdf_filename"])
        # session["text_instances"] = [ list(i["metadata"]["coordinates"]) for i in session["ret_response"] ]
        # print(session["text_instances"])
        # pdf_start = time.perf_counter()
        # session["save_path"] = highlight_chunk(
        #     session["text_instances"][0],
        #     session["input_pdf_name"],
        #     session["pdf_path"],
        #     session["page_nums"][0] - 1,
        # )
        # pdf_end = time.perf_counter()
        # pdf_total = pdf_end - pdf_start
        # print(f"Total time for highlighting is {pdf_total}")
        # return (
        #     session["llm_response"]["text"],
        #     session["pdf_url"],
        #     session["doc_names"],
        #     session['page_nums'],
        #     session["distances"]
        # )
        session["input_pdf_names"] = session["doc_paths"]
        session["output_pdf_filenames"] = [f"output_{str(uuid.uuid4())}.pdf" for _ in range(len(session["input_pdf_names"]))]
        tmp_folder = "/home/atharvainamdar/bankereaze/backend/venv/tmp"
        session["pdf_url"] = [f"http://34.121.205.19:8000/tmp/{i}#page={j}" for i,j in zip(session['output_pdf_filenames'], session['page_nums'])]
        session["pdf_paths"] = [os.path.join(tmp_folder, i) for i in session["output_pdf_filenames"]]
        session["text_instances"] = [ list(i["metadata"]["coordinates"]) for i in session["ret_response"] ]

        pdf_start = time.perf_counter()
        for i in range(len(session["input_pdf_names"])):
            highlight_chunk(
                session["text_instances"][i],
                session["input_pdf_names"][i],
                session["pdf_paths"][i],
                session["page_nums"][i] - 1,
            )
        pdf_end = time.perf_counter()
        pdf_total = pdf_end - pdf_start
        print(f"Total time for highlighting is {pdf_total}")
        return (
            session["llm_response"]["text"],
            session["pdf_url"],
            session["doc_names"],
            session['page_nums'],
            session["distances"]
        )

# --------------- Checklist feature --------------------------

def mode_checklist(history, *args, **kwargs):
    prompt = PromptTemplate(template=checklist_template, input_variables=["text"])
    llm_chain = LLMChain(prompt=prompt, llm=llm)
    try:
        res = llm_chain.predict(text=history[-1][1])
        return res
    except Exception:
        return "Sorry you have nothing to convert to checklist"

# --------------- Highlight feature --------------------------

def highlight_chunk(text_instances, pdf_path, save_path, page_number):
    doc = fitz.open(pdf_path)
    page = doc[page_number]
    for inst in text_instances:
        highlight = page.add_highlight_annot(inst)
        highlight.update()
    doc.save(save_path, garbage=4, deflate=True, clean=True)
    return save_path

# --------------- Compliance feature --------------------------

def mode_compliance(metadata_df):
    """
    This function processes a DataFrame containing metadata about circulars. It sorts the DataFrame by date, 
    formats the date column, and extracts information from the latest 100 records.
    
    The DataFrame is expected to have columns 'Circular number', 'Subject', 'Date', 'NewDeadline', and 'Status'.
    
    Args:
        metadata_df (pd.DataFrame): A DataFrame containing metadata about circulars. The DataFrame should have 
        columns 'Circular number', 'Subject', 'Date', 'NewDeadline', and 'Status'.
    
    Returns:
        tuple: A tuple containing six lists:
            - return_list: An empty list.
            - circular_list: A list of circular numbers from the latest 100 records.
            - date_list: A list of dates from the latest 100 records.
            - title_list: A list of subjects from the latest 100 records.
            - deadline_list: A list of deadlines from the latest 100 records.
            - status_list: A list of statuses from the latest 100 records.
    """

    circular_list = []
    date_list = []
    title_list = []
    status_list = []
    deadline_list = []
    recipient_list = []
    sender_list = []
    metadata_df['Date'] = pd.to_datetime(metadata_df['Date'], format='%d-%m-%Y', errors='coerce')#.dt.strftime('%d %b %Y') #.date
    # Sort the DataFrame by the 'date' column
    metadata_df = metadata_df.sort_values('Date',ascending=False).reset_index(drop=True)
    latest_rows = metadata_df
    latest_rows['Date'] = latest_rows['Date'].apply(lambda x: x.strftime("%d-%m-%Y"))
    for i in range(len(latest_rows)):
        circular_list.append(latest_rows['Circular number'][i])
        title_list.append(latest_rows['Subject'][i])
        date_list.append(latest_rows['Date'][i])
        deadline_list.append(latest_rows['NewDeadline'][i])
        status_list.append(latest_rows['Status'][i])
        recipient_list.append(latest_rows['recipients'][i])
        sender_list.append(latest_rows['sender'][i])
    # cypher_query = """
    # MATCH (c:Circulars)-[:has_title]->(t:Subject)
    # RETURN c.name AS Circular, c.date AS Date, t.subject AS subject
    # ORDER BY apoc.date.parse(c.date, 'ms', 'dd-MM-yyyy') DESC
    # LIMIT 10
    # """
    # with neo4j_driver.session() as neo_session:
    #     result = neo_session.run(cypher_query)
        
    #     # Process the query result
    #     for record in result:
    #         #return_list += f"Circular: <a href='#'>{record['Circular']}</a>, Date: {record['Date']}<br> Title: {record['subject']}<br>"
    #         circular_list.append(record['Circular'])
    #         date_list.append(record['Date'])
    #         title_list.append(record['subject'])
    #     #print((compliance_message, circular_list, date_list, title_list))
    
    return (circular_list, date_list, title_list, deadline_list, status_list, recipient_list, sender_list)

# --------------- Search with circular number feature --------------------------
# def mode_search_number(circular_number):
#     if circular_number == '':
#         return "Error: no circular number provided"
#     circular_list = []
#     date_list = []
#     title_list = []
#     cypher_query = f"""
#     MATCH (c:Circulars {{name: '{circular_number}'}})-[:has_title]->(t:Subject)
#     RETURN c,t;
#     """
#     with neo4j_driver.session() as neo_session:
#         result = neo_session.run(cypher_query)
#         data = result.data()
#         if not data:
#             return "Circular not found"
#         else:
#             for record in data:
#                 #return_string = f"Circular: {record['c']['name']}, Date: {record['c']['date']},Title: {record['t']['subject']}"
#                 circular_list.append(record['c']['name'])
#                 date_list.append(record['c']['date'])
#                 title_list.append(record['t']['subject'])
#                 session['context_document'] = record['c']['name']
#             return (circular_list, date_list, title_list)

# #---------------- Search with title feature------------------
# def search_title(keyword):
#     return_list = ""
#     circular_list = []
#     date_list = []
#     title_list = []
#     STOP_WORDS = {
#     "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
#     "has", "he", "in", "is", "it", "its", "of", "on", "that", "the",
#     "to", "was", "were", "will", "with"}
#     if keyword == "":
#         return "Error: no title provided"
#     cypher_query = "WITH $keywords AS keywords MATCH (n)-[:has_title]->(s:Subject) WHERE ANY(k IN keywords WHERE toLower(s.subject) CONTAINS toLower(k)) RETURN n,s"
#     with neo4j_driver.session() as neo_session:
#         keyword_list = keyword.split()
#         keyword_list = [word for word in keyword_list if word not in STOP_WORDS]
#         if len(keyword_list) < 1:
#             return "Please provide more keywords"
#         result = neo_session.run(cypher_query,keywords=keyword_list)
#         data = result.data()
#         if not data:
#             return "Circular does not exist"
#         else:
#             for record in data:
#                 #return_list += f"Circular: <a href='#'>{record['n']['name']}</a>, Date: {record['n']['date']}<br> Title: {record['s']['subject']}<br>"
#                 circular_list.append(record['n']['name'])
#                 date_list.append(record['n']['date'])
#                 title_list.append(record['s']['subject'])
#             return (circular_list,date_list,title_list)
        
# def parse_date(date_str):
#     try:
#         # Adjust the format '%d-%m-%Y' according to your date format
#         return datetime.strptime(date_str.strip(), '%d-%m-%Y').date()
#     except ValueError:
#         return None
    
# def search_date(date):
#     return_list = ""
#     circular_list = []
#     date_list = []
#     title_list = []
#     if date == '':
#         return "Error: no circular date provided"
#     dates_list = date.split()
#     print(dates_list)
#     parsed_dates = [parse_date(d) for d in dates_list]
#     if None in parsed_dates:
#         return "Error: Invalid date format provided. Please use YYYY-MM-DD format."
#     with neo4j_driver.session() as neo_session:
#         if len(dates_list) == 2:
#             start_date, end_date = parsed_dates
#             cypher_query = f"""
#             MATCH (c:Circulars)-[:has_title]->(t:Subject)
#             WHERE date(datetime({{day: toInteger(split(c.date, "-")[0]), month: toInteger(split(c.date, "-")[1]), year: toInteger(split(c.date, "-")[2])}})) >= date("{start_date}")  
#             AND date(datetime({{day: toInteger(split(c.date, "-")[0]), month: toInteger(split(c.date, "-")[1]), year: toInteger(split(c.date, "-")[2])}})) <= date("{end_date}")
#             RETURN c, t
#             """
#             result = neo_session.run(cypher_query)
#             data = result.data()
#             if not data:
#                 return "No circulars in the given date range"
#             else:
#                 for record in data:
#                     #return_list += f"Circular: <a href='#'> {record['c']['name']}</a>, Date: {record['c']['date']}<br> Title: {record['t']['subject']}<br>"
#                     circular_list.append(record['c']['name'])
#                     date_list.append(record['c']['date'])
#                     title_list.append(record['t']['subject'])

#                 return (circular_list,date_list,title_list)
#         elif len(dates_list) < 1:
#             return "Please provide dates"
#         elif len(dates_list) > 2:
#             return "Please only provide a specific date or a start date/end date combination in YYYY-MM-DD format"
#         else:
#             specific_date = parsed_dates[0]
#             cypher_query = f"""MATCH (c:Circulars)-[:has_title]->(t:Subject)
#             WHERE date(split(c.date, "-")[2] + "-" + split(c.date, "-")[1] + "-" + split(c.date, "-")[0]) = date('{specific_date}')
#             RETURN c,t"""
#             result = neo_session.run(cypher_query, dates=dates_list)
#             data = result.data()
#             print(data)
#             if not data:
#                 print("NO DATE")
#                 return "No circulars for the given date"
#             else:
#                 for record in data:
#                     #return_list += f"Circular: <a href='#'>{record['c']['name']}</a>, Date: {record['c']['date']}<br> Title: {record['t']['subject']}<br>"
#                     circular_list.append(record['c']['name'])
#                     date_list.append(record['c']['date'])
#                     title_list.append(record['t']['subject'])
#                 return (circular_list,date_list,title_list)
# --------------- Relevance feature --------------------------
# def mode_relevance(context):
#     """
#     This function queries a Neo4j database to find the recipients of a given circular. 
#     It then formats the results into an HTML table.
    
#     The function expects a Neo4j driver instance `neo4j_driver` to be available in the global scope.
    
#     Args:
#         context (str): The name of the circular to find the recipients for.
    
#     Returns:
#         str: An HTML table containing the recipients of the circular, or an error message if no recipients were found or if no context was provided.
#     """

#     result_json = {
#     "circular": context,
#     "addressedTo": []
#     }
#     # return_recipients = ""
#     if context is None:
#         return "Error: No context provided."
#     # prompt = PromptTemplate(template=relevance_template, input_variables=["text"])
#     # llm_chain = LLMChain(llm=llm, prompt=prompt)
#     # res = llm_chain.run(text = context)
#     # selected_document = session.get('selected_document', None)
#     # return f"\n {res}"
#     #circular_name = session.get('context_document', None)
#     cypher_query = f"""
#     MATCH (c:Circulars {{name: '{context}'}})-[:addressed_to]->(r:Recipients)
#     RETURN r.name AS Recipe;
#     """
#     with neo4j_driver.session() as neo_session:
#         result = neo_session.run(cypher_query)
#         data = result.data()
#         if len(data) >= 1:
#             for record in data:
#                 addressed_to = {
#                     'name' : record['Recipe']
#                 }
#                 result_json['addressedTo'].append(addressed_to)
#             result_json = json.dumps(result_json)
#             df = pd.read_json(result_json)
#             df = df.drop('circular', axis=1)
#             df['addressedTo'] = df['addressedTo'].apply(lambda x: x['name'])
#             df = df.rename(columns={'addressedTo': 'Addressed To'})
#             df = df.style.set_properties(subset=['Addressed To'], **{'text-align': 'center'})
#             html_table = df.to_html()
#             return html_table
#         else:
#             return "No recipients found "

# --------------- Action plan feature --------------------------
def mode_action_plan(circular_number, metadata_df):

    """
    This function extracts the action required and deadlines from a DataFrame for a given circular number.
    
    The DataFrame is expected to have columns 'Circular number', 'ActionRequired', 'PreviousDeadline', and 'NewDeadline'.
    
    Args:
        circular_number (str): The circular number to find the action plan for.
        metadata_df (pd.DataFrame): A DataFrame containing metadata about circulars. The DataFrame should have 
        columns 'Circular number', 'ActionRequired', 'PreviousDeadline', and 'NewDeadline'.
    
    Returns:
        tuple: A tuple containing three strings:
            - action_required: The action required for the circular, or a message indicating that no action was mentioned.
            - previous_deadline: The previous deadline for the circular, or a message indicating that no previous deadline was mentioned.
            - new_deadline: The new deadline for the circular, or a message indicating that no new deadline was mentioned.
    """

    if circular_number is None:
        return "Error: No context provided"
    # Hard-coding a circular number for testing.
    # circular_number = "SEBI/HO/CFD/DIL2/CIR/P/2019/76"
    filtered_data = metadata_df[metadata_df['Circular number'] == circular_number]
    action_required = filtered_data['ActionRequired'].values[0]
    previous_deadline = filtered_data['PreviousDeadline'].values[0]
    new_deadline = filtered_data['NewDeadline'].values[0]

    if not (pd.notnull(action_required) and action_required != ''):
        action_required = "No action mentioned"

    if not (pd.notnull(previous_deadline) and previous_deadline != ''):
        previous_deadline = "No Previous Deadline mentioned"
    
    if not (pd.notnull(new_deadline) and new_deadline != ''):
        new_deadline = "No New Deadline mentioned"

    # prompt = PromptTemplate(template=action_plan_template, input_variables=["text"])
    # llm_chain = LLMChain(llm=llm, prompt=prompt)
    # res = llm_chain.run(text = context)
    # selected_document = session.get('selected_document', None)
    # return f"\n {res}"
    return (action_required,previous_deadline,new_deadline)

# --------------- References feature --------------------------

def mode_references(context):
    """
    Retrieves information about references made by a circular document.

    Parameters:
    - context (str): The name of the circular document for which references are to be retrieved.

    Returns:
    - str: A JSON-formatted string containing information about the circular document and its references.
      The structure of the JSON is as follows:
      {
        "circular": [
          {
            "name": "CircularName",
            "date": "CurrDate",
            "CurrSubject": "CircularSubject"
          }
        ],
        "referredDocuments": [
          {
            "document": "Name",
            "date": "Year/Date",
            "explanation": "Explanation",
            "ReferredSubject": "ReferredSubject",
            "Nodelabel": "NodeLabels"
          }
        ],
        "relationship": "refers to"
      }

    """
    result_json = {
    "circular": [],
    "referredDocuments": [],
    "relationship" : "refers to"
}
    if context is None:
        return "Error: No context provided."
    #return_references = f"For the circular {context} <br>"
    #context = fitz.open(pdf_path)
    # prompt = PromptTemplate(template=reference_template, input_variables=["text"])
    # llm_chain = LLMChain(llm=llm, prompt=prompt)
    # res = llm_chain.run(text = context)
    # selected_document = session.get('selected_document', None)
    # return f"Circular {selected_document} \n {res}" 
    #circular_name = session.get('context_document', None)
    cypher_query = f"""
    MATCH (c:Circulars {{name: '{context}'}})
    MATCH (c)-[:has_title]->(c_title)
    MATCH (c)-[r:refers_to]->(n)
    OPTIONAL MATCH (n)-[:has_title]->(n_title)
    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, 
    n.name AS Name, n.date AS Date, n.year AS Year, 
    r.explanation as Explanation, 
    n_title.subject AS ReferredSubject,labels(n) AS NodeLabels; """
    with neo4j_driver.session() as neo_session:
        result = neo_session.run(cypher_query)
        data = result.data()
        if len(data)>=1:
            for record in data:
                print("Node Label", record['NodeLabels'])
                # specific_part = record['specific_part'] if record['specific_part'] else "Specific part not provided"
                Explanation = record['Explanation'] if record['Explanation'] else "Explanation not provided"
                referred_subject = record['ReferredSubject'] if record['ReferredSubject'] else "No alternative title"
                current_document = {
                    "name": record["CircularName"],
                    "date": record["CurrDate"],
                    "CurrSubject": record['CircularSubject']
                }
                if record['Date'] is None:
                    #return_references += f"Referred document: {record['Name']}, Year: {record['Year']}, Specific part: {specific_part}, Explanation : {Explanation} <br> "
                    referred_document = {
                    "document": record["Name"],
                    "date": record["Year"],
                    # "specificPart": specific_part,
                    "explanation": Explanation,
                    "ReferredSubject": referred_subject,
                    "Nodelabel": record['NodeLabels']
                }
                    result_json["referredDocuments"].append(referred_document)
                elif record['Year'] is None:
                    #return_references += f"Referred document: {record['Name']}, Date: {record['Date']}, Specific part: {specific_part}, Explanation : {Explanation} <br> "
                    referred_document = {
                    "document": record["Name"],
                    "date": record["Date"],
                    # "specificPart": specific_part,
                    "explanation": Explanation,
                    "ReferredSubject": referred_subject,
                    "Nodelabel": record['NodeLabels']
                }
                    result_json["referredDocuments"].append(referred_document)
            result_json['circular'].append(current_document)
            return json.dumps(result_json)
        else:
            return "No relationships for this document"



# --------------- Changes feature --------------------------

def mode_changes(context):
    """
    Retrieves information about changes made by a circular document.

    Parameters:
    - context (str): The name of the circular document for which changes are to be retrieved.

    Returns:
    - str: A JSON-formatted string containing information about the circular document and its changes.
      The structure of the JSON is as follows:
      {
        "circular": [
          {
            "name": "CircularName",
            "date": "CurrDate",
            "CurrSubject": "CircularSubject"
          }
        ],
        "referredDocuments": [
          {
            "document": "Name",
            "date": "Year/Date",
            "explanation": "Explanation",
            "ReferredSubject": "ReferredSubject",
            "Nodelabel": "NodeLabels"
          }
        ],
        "relationship": "makes changes to"
      }
    """

    # return_changes = ""
    if context is None:
        return "Error: No context provided."
    result_json = {
    "circular": [],
    "referredDocuments": [],
    "relationship" : "makes changes to"
}
    #context = fitz.open(pdf_path)
    # first_prompt = PromptTemplate(template=reference_template, input_variables=["text"])
    # second_prompt = PromptTemplate(template=changes_template, input_variables=["text","references"])
    # first_chain = LLMChain(llm=llm, prompt=first_prompt, output_key="references")
    # second_chain = LLMChain(llm=llm, prompt=second_prompt, output_key="changes")
    # overall_chain = SequentialChain(chains=[first_chain, second_chain],
    # input_variables=["text"],
    # output_variables=["references", "changes"],
    # verbose=True)
    # res = overall_chain({'text':context})
    # selected_document = session.get('selected_document', None)
    # return f"Circular {selected_document} \n {res['changes']}" 
    #circular_name = session.get('context_document', None)
    cypher_query = f"""
    MATCH (c:Circulars {{name: '{context}'}})
    MATCH (c)-[:has_title]->(c_title)
    MATCH (c)-[d:makes_changes_to]->(n)
    OPTIONAL MATCH (n)-[:has_title]->(n_title)
    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, 
    n.name AS Name, n.date AS Date, n.year AS Year, 
    d.explanation as Explanation, 
    n_title.subject AS ReferredSubject, labels(n) AS NodeLabels;
    """
    with neo4j_driver.session() as neo_session:
        result = neo_session.run(cypher_query)
        data = result.data()
        if len(data) >= 1:
            for record in data:
                Explanation = record['Explanation'] if record['Explanation'] else "Explanation not provided"
                #Portion = record['Portion'] if record['Portion'] else "Specific part not provided"
                referred_subject = record['ReferredSubject'] if record['ReferredSubject'] else "No alternative title"
                current_document = {
                    "name": record["CircularName"],
                    "date": record["CurrDate"],
                    "CurrSubject": record['CircularSubject']
                }
                if record['Date'] is None:
                    #return_changes += f"Changed document: {record['Name']}, Year: {record['Year']}, Change: {Change}, Portion : {Portion} <br> "
                    change_documents = {
                    "document": record["Name"],
                    "date": record["Year"],
                    "explanation": Explanation,
                    # "specificPart": Portion,
                    "ReferredSubject": referred_subject,
                    "Nodelabel": record['NodeLabels']
                }
                    result_json["referredDocuments"].append(change_documents)
                elif record['Year'] is None:
                    #return_changes += f"Changed document: {record['Name']}, Date: {record['Date']}, Change: {Change}, Portion : {Portion} <br> "
                    change_documents = {
                    "document": record["Name"],
                    "date": record["Date"],
                    "explanation": Explanation,
                    # "specificPart": Portion,
                    "ReferredSubject": referred_subject,
                    "Nodelabel": record['NodeLabels']
                }
                    result_json["referredDocuments"].append(change_documents)
            result_json['circular'].append(current_document)        
            return json.dumps(result_json)
        else:
            return "No changes mentioned"

app.after_request(allow_cors)

oauth = OAuth(app)
google = oauth.register(
    name="google",
    client_id="209037928861-4knb0krv7s079lj3n48nohclctq7mnrn.apps.googleusercontent.com",
    client_secret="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",
    access_token_url="https://accounts.google.com/o/oauth2/token",
    access_token_params=None,
    authorize_url="https://accounts.google.com/o/oauth2/auth",
    authorize_params=None,
    redirect_uri="http://bankereaze.chat/authorize",
    api_base_url="https://www.googleapis.com/oauth2/v1/",
    userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",  # This is only needed if using openId to fetch user info
    client_kwargs={"scope": "openid email profile"},
    jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
)

@app.route("/")
@login_required
def hello_world():
    email = dict(session)["profile"]["email"]
    return f"Hello, you are logge in as {email}!"

@app.route("/login", methods=["GET", "POST"])
def login():
    app.config["SESSION_COOKIE_NAME"] = "google-login-session"
    app.config["SESSION_PERMANENT"] = True
    google = oauth.create_client("google")  # create the google oauth client
    redirect_uri = url_for("authorize", _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route("/authorize")
def authorize():
    google = oauth.create_client("google")  # create the google oauth client
    # token = (
    #     google.authorize_access_token()
    # )  # Access token from google (needed to get user info)
    resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
    user_info = resp.json()
    # user = oauth.google.userinfo()  # uses openid endpoint to fetch user info
    # Here you use the profile/user data that you got and query your database find/register the user
    # and set ur own data in the session not the profile from google
    session["profile"] = user_info
    session["authenticated"] = True
    session["token"] = "some-server-token"
    session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
    return redirect("http://bankereaze.chat/chat")

# authenticated_users = set()

# @app.route('/check_authentication', methods=['GET'])
# def check_authentication():
#     # Check if the user is authenticated based on the session variable
#     if session.get('authenticated'):
#         return '', 200  # User is authenticated, return a 200 status code
#     else:
#         return '', 401  # User is not authenticated, return a 401 status code

@app.route("/logout")
def logout():
    session.clear()
    return redirect("http://bankereaze.chat")


# Store sign-up details in a CSV file
def store_signup_details(name, email, password):
    print("storing")
    with open("signup_details.csv", mode="a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([name, email, password])


# Authenticate login details
def authenticate_login(email, password):
    with open("signup_details.csv", mode="r") as file:
        reader = csv.reader(file)
        for row in reader:
            if row[1] == email and row[2] == password:
                return True
        return False


# @app.route("/signup", methods=["POST"])
# def signup():
#     data = request.json
#     name = data["name"]
#     email = data["email"]
#     password = data["password"]
#     print(data)
#     store_signup_details(name, email, password)

#     return jsonify({"message": "Sign-up successful"})


# @app.route("/logindb", methods=["POST"])
# def logindb():
#     data = request.json
#     email = data["email"]
#     password = data["password"]
#     print(data)

#     if authenticate_login(email, password):
#         print("sucess")
#         return jsonify({"message": "Login successful"})
#     else:
#         print("fail")
#         return jsonify({"message": "Invalid login credentials"})


if __name__ == "__main__":
    app.config["SESSION_TYPE"] = "filesystem"
    # sess.init_app(app)
    app.run(debug=True)
    app.run()
