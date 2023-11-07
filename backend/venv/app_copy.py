import math
import sys
import os
import pandas as pd
import time
import json
import torch
import shutil
import csv
import pathlib
import rich
import uuid
import fitz
from rich import print
from flask import Flask, redirect, url_for, session, jsonify, request
from flask_session import Session
from datetime import timedelta
import requests
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, JSON,create_engine,Index
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB



# Local imports
import config as cfg
from model import get_model, get_tokenizer, get_llm
from retriever import Retriever, vectordb, global_retriever, accounting_retriever, creditcard_retriever, asset_retriever, fin_retriever
from prompts import rag_template, template, markdown_template, checklist_template, help_message

# Langchain imports
from langchain import LLMChain
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from langchain.chains.qa_with_sources import load_qa_with_sources_chain
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts.prompt import PromptTemplate
from langchain.llms import VLLM
from langchain.llms import HuggingFaceTextGenInference
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
from langchain.chat_models import ChatOpenAI
from langchain.llms import VLLMOpenAI


# decorator for routes that should be accessible only by logged in users
from auth_decorator import login_required
from authlib.integrations.flask_client import OAuth
from werkzeug.middleware.proxy_fix import ProxyFix


app = Flask(__name__, static_folder="/home/atharva_inamdar/bankereaze/frontend/build", static_url_path="/")
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
app.secret_key = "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k8B"
oauth = OAuth(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

#------------------ database declarations-----------------
engine = create_engine(f'{cfg.DB_URL}/{cfg.Table_name}')
print(f'{cfg.DB_URL}/{cfg.Table_name}')
Session = sessionmaker(bind=engine)
Base = declarative_base()

def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response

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
pdf_folder_path = "/home/atharva_inamdar/pdf"

#----------DB class-------------

class Chat(Base):

    __tablename__ = 'chat_table'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String)
    message = Column(JSONB)
    chatname= Column(String)
    __table_args__ = (Index('idx_chat_table_username', username),)

#---------------- API routes -----------------

#---------------frontend api--------------
@app.route('/chat')
@login_required
def chat_display():
            
            return app.send_static_file('index.html')

@app.route('/')
def index():
    return app.send_static_file('index.html')

#-----------backend api--------------
@app.route('/delete_chat', methods=['POST'])
def delete_chat():
    try:
        data = request.get_json(force=True)  # Validate JSON
        chat_name = data.get('chatname')
        chat_id = data.get('chatid')
        username = session.get('profile', {}).get('email')

        if chat_name is None or chat_id is None or username is None:
            return jsonify({"error": "Invalid request parameters"}), 400

        session_db = Session()

        # Query the database to find the chat record based on chat name, chat id, and username
        chat = session_db.query(Chat).filter_by(chatname=chat_name, id=chat_id, username=username).first()

        if chat:
            session_db.delete(chat)
            session_db.commit()
            return jsonify({'message': 'Chat deleted successfully'}), 200
        else:
            return jsonify({"error": "Chat not found"}), 404

    except Exception as e:
        session_db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
            # Close the session to release resources
            session_db.close()
@app.route('/save_chat', methods=['POST'])
def save_chat():
    session_db = Session()  # Create a new database session
    try:
        data = request.get_json(force=True)
        print("data",data)  # Validate JSON
    except:
        session_db.close()  # Ensure session is closed on error
        return jsonify({"error": "Invalid JSON format"}), 400

    username = session.get('profile', {}).get('email') # Get username from session
    if not username:
        session_db.close()  # Ensure session is closed if user is not logged in
        return jsonify({"error": "User not logged in"}), 401

    try:
        chat_id = data.get('chatId')  # Get the chat ID if provided

        if chat_id:
            # Update existing chat record
            chat = session_db.query(Chat).filter_by(id=chat_id, username=username).first()
            if chat:
                existing_messages = json.loads(chat.message)
                print(type(existing_messages))
                # Assume existing_messages is a list, no need to check or wrap

                new_messages = data.get('messages')
                new_messages = {'chat':new_messages}
                print(type(new_messages))
                # Assume new_messages is properly formatted as a list of messages

                # Extend the existing messages list with the new messages
                existing_messages['chat'] += new_messages['chat']
                
            
                chat.message = json.dumps(existing_messages)  # Serialize back to JSON
            else:
                session_db.close()  # Ensure session is closed if chat is not found
                return jsonify({"error": "Chat not found"}), 404
        else:
            # Create a new chat record
            user_msg = data['chat'][0]['text']
            words = user_msg.split(' ')
            chatname = ' '.join(words[:5])
            message = json.dumps(data)  # Convert JSON object to string
            chat = Chat(username=username, message=message, chatname=chatname)
            session_db.add(chat)

        session_db.commit()  # Commit the changes
        return jsonify({'message': 'Chat saved successfully'}), 200

    except Exception as e:
        print(e)
        session_db.rollback()  # Rollback in case of exception
        return jsonify({"error": str(e)}), 500
    finally:
        session_db.close()  

@app.route('/get_chatnames', methods=['GET'])
def get_firstnames():
    try:
        # Get username from the query parameter
        username = session.get('profile', {}).get('email')
        
        # Ensure that a username is provided in the query parameter
        if username is None:
            return jsonify({"error": "Username is missing in the query parameter"}), 400

        # Create a new session for this request
        
        session_db = Session()

        try:
            # Query the database to retrieve firstnames in descending order of id
            
            chatnames = session_db.query(Chat.id, Chat.chatname).filter(Chat.username == username).order_by(Chat.id.desc()).all()


            # Extract the chatnames values from the result
    
            chat_list = [{"id": chat[0], "name": chat[1]} for chat in chatnames]
            
            return jsonify({'chats': chat_list}), 200

        except Exception as e:
            print(e) 
            # Handle exceptions and close the session
            return jsonify({"error": str(e)}), 500

        finally:
            # Close the session to release resources
            session_db.close()

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/get_messages', methods=['GET'])
def get_messages():
    try:
        # Get username from the session
        username = session.get('profile', {}).get('email')
        
        # Get firstname from the frontend (sent in the query parameter)
        chatname = session.get('chatname')
        chat_id = session.get('chatid') 
        
        # Ensure that a firstname is provided in the query parameter
        if chatname is None:
            return jsonify({"error": "Firstname is missing in the query parameter"}), 400

        # Create a new session for this request
        session_db = Session()

        try:
            # Query the database to retrieve messages based on firstname and username
            results = session_db.query(Chat.message).filter(Chat.id == chat_id, Chat.chatname == chatname, Chat.username == username).all()
            
            # Extract the messages from the result
            messages = [json.loads(msg[0]) for msg in results]
            
            return jsonify({'messages': messages}), 200
        except Exception as e:
            print(e)
            # Handle exceptions and close the session
            return jsonify({"error": str(e)}), 500

        finally:
            # Close the session to release resources
            session_db.close()

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_chatnames_api', methods=['POST'])
def get_chat_messages():
    try:
        data = request.get_json()  # Get JSON data from the request body
        chat_name = data.get('chatName')  # Get the 'chatName' property from the JSON data
        chat_id = data.get('chatId')
        # Set session variable 'chatname' with the received chat_name
        session['chatname'] = chat_name
        session['chatid'] = chat_id 
        
        return jsonify({'message': 'Chat name received and session variable set successfully'}), 200
    
    except Exception as e:
        print(e)
        return jsonify({'error': 'Failed to process the request'}), 500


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
        with open('/home/atharva_inamdar/bankereaze/backend/venv/responses.txt', mode = 'a') as f:
            b = json.dumps(b)
            f.write(b + "\n")
        return a
    else:
        a = jsonify({"asstresponse": assistant_response})
        b = {"query": user_input,
             "asstresponse": assistant_response,
             "mode": session['mode'],
             "model": cfg.MODEL_API + "::" + cfg.MODEL_PATH,
             "topic": session['topic']
             }
        with open('/home/atharva_inamdar/bankereaze/backend/venv/responses.txt', mode = 'a') as f:
            b = json.dumps(b)
            f.write(b + "\n")
        return a

def switch_mode_and_respond(user_input, mode, history):
    if mode == user_input[1:]:
        res = f"You are already in {mode} mode"
        return res

    elif user_input == "/chat":
        res = f"Now you are in chat mode"
        session["mode"] = "chat"
        return res

    elif user_input == "/search":
        res = f"""You are in search mode"""
        session["mode"] = "search"
        return res

    elif user_input == "/checklist":
        res = mode_checklist(history)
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
        save_paths = [f"/home/atharva_inamdar/bankereaze/backend/venv/tmp/{i}.pdf" for i in session['doc_names_temp']]
        save_path = f"/home/atharva_inamdar/bankereaze/backend/venv/tmp/{session['doc_names_temp'][0]}.pdf"
        for i, j in zip(session['doc_paths'], save_paths):
            shutil.copyfile(i, j)
        # shutil.copyfile(session['doc_paths'][0], save_path)
        session['pdf_url'] = [f"https://bankereaze.chat:8000/tmp/{i}.pdf#page={j}" for i,j in zip(session['doc_names_temp'], session['page_nums'])]
        # return (session["llm_response"]["text"],
        #         f"http://bankereaze.chat:8000/tmp/{session['doc_names_temp'][0]}.pdf#page={session['page_nums'][0]}",
        #         session["doc_names"],
        #         session["page_nums"],
        #         session["distances"]
        #         )
        return (session["llm_response"]["text"],
                session['pdf_url'],
                session["doc_names"],
                session["page_nums"],
                session["distances"]
                )
    else:
        # session["input_pdf_name"] = session["doc_paths"][0]
        # session["output_pdf_filename"] = f"output_{str(uuid.uuid4())}.pdf"
        # tmp_folder = "/home/atharva_inamdar/bankereaze/backend/venv/tmp"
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
        tmp_folder = "/home/atharva_inamdar/bankereaze/backend/venv/tmp"
        session["pdf_url"] = [f"https://bankereaze.chat:8000/tmp/{i}#page={j}" for i,j in zip(session['output_pdf_filenames'], session['page_nums'])]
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
    except:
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
    token = (
        google.authorize_access_token()
    )  # Access token from google (needed to get user info)
    resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
    user_info = resp.json()
    user = oauth.google.userinfo()  # uses openid endpoint to fetch user info
    # Here you use the profile/user data that you got and query your database find/register the user
    # and set ur own data in the session not the profile from google
    session["profile"] = user_info
    session["authenticated"] = True
    session["token"] = "some-server-token"
    session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
    return redirect(f"http://bankereaze.chat/chat")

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
    
    return jsonify({"message": "session cleared"}), 200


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
