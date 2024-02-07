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
from tabulate import tabulate
import requests
import platform 
from amazon_metadata import get_metadata_list

from rich import print
from flask import Flask, redirect, url_for, session, jsonify, request
from flask_session import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, create_engine, Index
from sqlalchemy.dialects.postgresql import JSONB

# Neo4J import
from neo4j import GraphDatabase

# Local imports
import config as cfg

# from app_platform.platform_service import PlatformServiceProvider
from app_platform.platform_service import DzPlaformClient, AWS_Service, Azure_Service

# from model import get_llm
from retriever import (
    vectordb,
    global_retriever,
    accounting_retriever,
    creditcard_retriever,
    asset_retriever,
    fin_retriever,
    sebi_retriever
)
from prompts import (
    rag_template,
    checklist_template,
    help_message,
    explanation_prompt,
)

import pdfplumber
# Langchain imports
from langchain import LLMChain
from langchain.chains import ConversationalRetrievalChain
from langchain.prompts.prompt import PromptTemplate


# decorator for routes that should be accessible only by logged in users
from auth_decorator import login_required
from authlib.integrations.flask_client import OAuth
from werkzeug.middleware.proxy_fix import ProxyFix


app = Flask(
    __name__,
    static_folder=os.path.join(cfg.PROJECT_FOLDER_PATH, "frontend/build"),
    static_url_path="/",
)

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
app.secret_key = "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k8B"
oauth = OAuth(app)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# # ------------------ database declarations-----------------
# engine = create_engine(f"{cfg.DB_URL}/{cfg.Table_name}")
# print(f"{cfg.DB_URL}/{cfg.Table_name}")
# Session = sessionmaker(bind=engine)
# ##.......................
Base = declarative_base()

def extract_html(output):
    start_marker = '```html'
    end_marker = '```'
    start_index = output.lower().find(start_marker)
    if start_index != -1:
        # Adjust the start_index to exclude '```json'
        start_index += len(start_marker)
        
        # Extract the content from '```json' onwards
        content_after_start = output[start_index:]
        
        # Find the end of the code block
        end_index = content_after_start.find(end_marker)
        if end_index != -1:
            # Extract the content within the code block
            result_text = content_after_start[:end_index].strip()
            result_text = result_text.replace('"', '\\"')
        else:
            print(output)
            result_text = "The was an error extracting the text"
    else:
        print(output)
        result_text = "The was an error extracting the text"

    return result_text

def read_pdf_file(file_name):
   text = ""
   with pdfplumber.open(file_name) as pdf:
      print(pdf.pages)
      for page in pdf.pages:
         page_text = page.extract_text()
         text += page_text
   return text

def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response

# # # Loading Neo4J driver
# neo4j_driver = GraphDatabase.driver(cfg.NEO4J_URI, auth=(cfg.NEO4J_USERNAME, cfg.NEO4J_PASSWORD))

# Reading metadata file for action 
print(os.getcwd())
print(f"csv_path:{cfg.CSV_PATH}")
csv_file = pd.read_csv(cfg.CSV_PATH)
circular_file_path = cfg.CIRCULAR_FILE_PATH
path_csv = pd.read_csv(circular_file_path)


##............
## using abc class for platform service provider

provider = cfg.SERVICE

if provider.upper() == 'AZURE':
    service = Azure_Service(cfg)
elif provider.upper() == 'AWS':
    service = AWS_Service(cfg)
else:
    raise ValueError(f"Unsupported service provider: {provider}")

dz_platform = DzPlaformClient(service) 
llm = dz_platform.dz_llm()
neo4j_driver = dz_platform.dz_graph_db()
# Session = dz_platform.dz_rdbms_db()


##...........................



#............. testing llm with platfrom_service :  using normal classes
# usage
# platform_service = PlatformServiceProvider(cfg)
# selected_service = platform_service.get_service_instance()

# Now you can use the selected service
# selected_service.perform_operation()
# print(selected_service.get_llm())
# llm =selected_service.get_llm()

### ....................................

# neo4j_driver = selected_service.get_graph_database()

# # Loading LLM
# llm = get_llm()
llm_chain = LLMChain(llm=llm, prompt=PromptTemplate.from_template(rag_template))
qa = ConversationalRetrievalChain.from_llm(
    llm,
    vectordb.as_retriever(
        search_kwargs={"k": 5}, return_source_documents=cfg.RETURN_SOURCE_DOCUMENTS
    ),
)

model_name = cfg.MODEL_PATH

### .TGI model ...............
# if cfg.MODEL_API == "TGI":
#     url = cfg.SERVE_URL
#     res = requests.get(url + "info")
#     # res_status = res.status_code
#     if res.ok:
#         res_json = res.json()
#         model_name = res_json['model_id']
#     else:
#         print(f"Model is not available at {cfg.SERVE_URL}")

###....................

print("llm " + cfg.MODEL_API + "::" + cfg.MODEL_PATH + " " + "loaded")

# Loading document name to id mapping
with open("doc_links.json", mode="r") as f:
    doc_links = f.readlines()[1:-2]
    doc_links = [eval(eval(i)[0]) for i in doc_links]
print("Document mapping loaded")
print("Bot is ready")

# Documents folder
pdf_folder_path = cfg.PDF_PATH
sebi_pdf_folder_path = cfg.SEBI_PDF_PATH
sebi_all_pdfs = os.path.join(cfg.PROJECT_FOLDER_PATH, "frontend/public/Circular_Files")

# ----------DB class-------------


class Chat(Base):
    __tablename__ = "chat_table"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String)
    message = Column(JSONB)
    chatname = Column(String)
    __table_args__ = (Index("idx_chat_table_username", username),)


# ---------------- API routes -----------------
@app.route('/update-session', methods=['POST'])
def update_session():
    data = request.json
    session['context_document'] = data.get('circularName')
    print(data.get('circularName'))
    return jsonify(message='Session variable set')

@app.route('/explanation', methods=['POST'])
def explanation():
    circ1_text = " "
    circ2_text = " "
    data = request.json
    start_node = data.get('startNode')
    end_node = data.get('endNode')
    print(start_node, end_node)
    explain_query = f"""
    match (c:Circulars {{normalized_name:"{start_node}"}})-[r:makes_changes_to]-> (c2:Circulars {{normalized_name: "{end_node}"}})
    return r.explanation_final as Explanation
"""
    try:
        with neo4j_driver.session() as neo_session:
            result = neo_session.run(explain_query)
            data = result.data()
        if data[0]['Explanation']:
            print(data[0]['Explanation'])
            return jsonify(data[0]['Explanation'])
        else:
            file1_name = path_csv.loc[path_csv['Circular number'] == start_node, 'File Name'].values[0]
            file2_name = path_csv.loc[path_csv['Circular number'] == end_node, 'File Name'].values[0]
            circ1_path = os.path.join(sebi_all_pdfs, file1_name)
            circ2_path = os.path.join(sebi_all_pdfs, file2_name)
            # if os.path.exists(circ1_path) and os.path.exists(circ2_path):
            circ1_text = read_pdf_file(circ1_path)
            circ2_text = read_pdf_file(circ2_path)
            prompt = PromptTemplate(template=explanation_prompt, input_variables=["circular1","circular2"])
            explanation_chain = LLMChain(llm=llm, prompt=prompt)
            explanation_result = explanation_chain.run(circular1 = circ1_text, circular2 = circ2_text)
            if cfg.MODEL_PATH == "gpt-4-1106-preview":
                explanation_result = extract_html(explanation_result)
            if explanation_result == "The was an error extracting the text":
                return jsonify("We encountered an error, please try again.")
            update_query = f"""MATCH (c:Circulars {{normalized_name:"{start_node}"}})-[r:makes_changes_to]->(c2:Circulars {{normalized_name: "{end_node}"}})
            SET r.explanation_final = "{explanation_result}"
            """
            with neo4j_driver.session() as neo_session:
                neo_session.run(update_query)
            return jsonify(explanation_result)

    except Exception as e:
        print(e)
        return jsonify("The changed document is not accessible")
# ---------------frontend api--------------
@app.route("/chat")
# @login_required
def chat():
    """
    Serve the chat interface static file.

    This route is protected with a login requirement, meaning that only authenticated
    users can access this page. Upon successful authentication, the user is directed
    to the chat interface provided by the chat.js static file.

    Returns:
        The static file 'index.html' that contains the chat interface.
    """
    return app.send_static_file("index.html")

@app.route("/login_page")
def login_page():
    """
    Serve the login page static file.

    This route is accessible without authentication and provides the user with
    the login.js static file which contains the necessary frontend components
    for the user to perform login operations.

    Returns:
        The static file 'index.html' that contains the login page.
    """
    return app.send_static_file("index.html")

@app.route("/")
def index():
    """
    Serve the homepage static file.

    This is the root route of the web application and serves the 'index.html' static file.
    It is typically used to provide the landing page of the website, which could be the
    login page or a welcome page depending on the application's flow.

    Returns:
        The static file 'index.html' that acts as the homepage.
    """
    return app.send_static_file("index.html")


# -----------backend api--------------
@app.route("/delete_chat", methods=["POST"])
def delete_chat():
    """
    Delete a specific chat from the database.

    This endpoint accepts a POST request with JSON content including the
    'chatname', 'chatid', and uses the 'username' from the current session.
    It performs a deletion of a chat record from the database that matches
    these parameters. If the chat is found and the user is authorized,
    the chat is deleted. If any of the parameters are missing or the chat
    does not exist, it returns an appropriate error message.

    JSON Payload:
    - chatname (str): The name of the chat to be deleted.
    - chatid (int): The unique identifier of the chat to be deleted.

    Response:
    - On successful deletion, it returns a JSON with a success message and a 200 status code.
    - If the chat is not found, it returns a JSON with an error message and a 404 status code.
    - If the request parameters are invalid, it returns a JSON with an error message and a 400 status code.
    - On exceptions during the process, it prints the exception, rolls back the transaction,
      and returns a JSON with an error message and a 500 status code.

    The response includes a JSON object indicating the result of the operation.

    Examples:
    POST /delete_chat
    Payload: {"chatname": "Daily Standup", "chatid": 101}
    Successful Response: {"message": "Chat deleted successfully"}
    Not Found Response: {"error": "Chat not found"}
    Invalid Parameters Response: {"error": "Invalid request parameters"}

    Note:
    - The function assumes an active database session 'session_db' is managed.
    - It requires the user to be logged in and the username to be stored in the session.
    - Database session is closed upon completion to release resources.
    - Exceptions are caught and handled, and database transactions are rolled back to maintain integrity.

    """
    try:
        data = request.get_json(force=True)  # Validate JSON
        chat_name = data.get("chatname")
        chat_id = data.get("chatid")
        username = session.get("profile", {}).get("email")

        if chat_name is None or chat_id is None or username is None:
            return jsonify({"error": "Invalid request parameters"}), 400

        session_db = Session()

        # Query the database to find the chat record based on chat name, chat id, and username
        chat = (
            session_db.query(Chat)
            .filter_by(chatname=chat_name, id=chat_id, username=username)
            .first()
        )

        if chat:
            session_db.delete(chat)
            session_db.commit()
            return jsonify({"message": "Chat deleted successfully"}), 200
        else:
            return jsonify({"error": "Chat not found"}), 404

    except Exception as e:
        print(e)
        session_db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        # Close the session to release resources
        session_db.close()


@app.route("/save_chat", methods=["POST"])
def save_chat():
    """
    Save or update a chat in the database.

    This endpoint accepts a POST request with JSON content that represents
    either a new chat to be saved or updates to an existing chat. It uses
    the 'username' from the current session to associate the chat with a user.

    The function distinguishes between creating a new chat record and updating
    an existing one based on the presence of a 'chatId' in the request data.
    For updates, it appends new messages to the existing chat record. For new
    chats, it creates a new record with a chat name derived from the first
    five words of the first message and saves it to the database.

    Request JSON should have the following structure:
    - For updating existing chat: {"chatId": <id>, "messages": [{"text": <message>, ...}, ...]}
    - For saving new chat: {"chat": [{"text": <message>, ...}, ...]}

    Response:
    - On successful save or update, it returns a JSON with a success message and a 200 status code.
    - If the JSON format is invalid, it returns a JSON with an error message and a 400 status code.
    - If the user is not logged in, it returns a JSON with an error message and a 401 status code.
    - If the chat to update is not found, it returns a JSON with an error message and a 404 status code.
    - On exceptions during database operations, it returns a JSON with an error message and a 500 status code.

    Examples:
    POST /save_chat
    Payload for new chat: {"chat": [{"text": "Hello, this is a new chat message."}]}
    Response: {"message": "Chat saved successfully"}
    Payload for updating chat: {"chatId": 1, "messages": [{"text": "An update to the existing chat."}]}
    Response: {"message": "Chat saved successfully"}

    Note:
    - The function assumes that an instance of 'Session' for database interaction is globally available.
    - It ensures that the database session is closed upon completion to release resources, even in the event of an error.
    - It prints and handles exceptions, performing a rollback on the database if needed to maintain data integrity.
    
    """
    session_db = Session()  # Create a new database session
    try:
        data = request.get_json(force=True)
        print("data", data)  # Validate JSON
    except Exception as e: 
        print(e)
        session_db.close()  # Ensure session is closed on error
        return jsonify({"error": "Invalid JSON format"}), 400

    username = session.get("profile", {}).get("email")  # Get username from session
    if not username:
        session_db.close()  # Ensure session is closed if user is not logged in
        return jsonify({"error": "User not logged in"}), 401

    try:
        chat_id = data.get("chatId")  # Get the chat ID if provided

        if chat_id:
            # Update existing chat record
            chat = (
                session_db.query(Chat).filter_by(id=chat_id, username=username).first()
            )
            if chat:
                existing_messages = json.loads(chat.message)
                print(type(existing_messages))
                # Assume existing_messages is a list, no need to check or wrap

                new_messages = data.get("messages")
                new_messages = {"chat": new_messages}
                print(type(new_messages))
                # Assume new_messages is properly formatted as a list of messages

                # Extend the existing messages list with the new messages
                existing_messages["chat"] += new_messages["chat"]

                chat.message = json.dumps(existing_messages)  # Serialize back to JSON
            else:
                session_db.close()  # Ensure session is closed if chat is not found
                return jsonify({"error": "Chat not found"}), 404
        else:
            # Create a new chat record
            user_msg = data["chat"][0]["text"]
            words = user_msg.split(" ")
            chatname = " ".join(words[:5])
            message = json.dumps(data)  # Convert JSON object to string
            chat = Chat(username=username, message=message, chatname=chatname)
            session_db.add(chat)

        session_db.commit()  # Commit the changes
        return jsonify({"message": "Chat saved successfully"}), 200

    except Exception as e:
        print(e)
        session_db.rollback()  # Rollback in case of exception
        return jsonify({"error": str(e)}), 500
    finally:
        session_db.close()


@app.route("/get_chatnames", methods=["GET"])
def get_firstnames():
    """
    Retrieve chat names associated with a user.

    This endpoint returns a list of chat names and their IDs for the user
    currently in session. The chat names are returned in descending order
    of their IDs, which typically represents the order of creation.

    The user's email is expected to be stored in the session under 'profile'.

    Responses:
    - Returns a JSON object with a list of chat names on success with a 200 status code.
    - If the username is not found in the session, returns an error with a 400 status code.
    - On any other exception, returns an error with a 500 status code.

    Note:
    - This function assumes an active database session is created within the function scope.
    - The session is closed before returning the response to ensure resources are released.
    """
    try:
        # Get username from the query parameter
        username = session.get("profile", {}).get("email")

        # Ensure that a username is provided in the query parameter
        if username is None:
            return jsonify({"error": "Username is missing in the query parameter"}), 400

        # Create a new session for this request

        session_db = Session()

        try:
            # Query the database to retrieve firstnames in descending order of id

            chatnames = (
                session_db.query(Chat.id, Chat.chatname)
                .filter(Chat.username == username)
                .order_by(Chat.id.desc())
                .all()
            )

            # Extract the chatnames values from the result

            chat_list = [{"id": chat[0], "name": chat[1]} for chat in chatnames]

            return jsonify({"chats": chat_list}), 200

        except Exception as e:
            print(e)
            # Handle exceptions and close the session
            return jsonify({"error": str(e)}), 500

        finally:
            # Close the session to release resources
            session_db.close()

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/get_messages", methods=["GET"])
def get_messages():
    """
    Retrieve messages for a specific chat and user.

    The endpoint fetches messages from the database for a given chat ID and
    chat name, which should belong to the user currently in session. The messages
    are returned as a list of JSON objects.

    The user's email, the chat name, and chat ID are expected to be stored in the
    session under 'profile', 'chatname', and 'chatid' respectively.

    Responses:
    - Returns a JSON object with a list of messages on success with a 200 status code.
    - If the chat name is not provided in the session, returns an error with a 400 status code.
    - On any other exception, returns an error with a 500 status code.

    Note:
    - This function assumes an active database session is created within the function scope.
    - The session is closed before returning the response to ensure resources are released.
    """
    try:
        # Get username from the session
        username = session.get("profile", {}).get("email")

        # Get firstname from the frontend (sent in the query parameter)
        chatname = session.get("chatname")
        chat_id = session.get("chatid")

        # Ensure that a firstname is provided in the query parameter
        if chatname is None:
            return jsonify(
                {"error": "Firstname is missing in the query parameter"}
            ), 400

        # Create a new session for this request
        session_db = Session()

        try:
            # Query the database to retrieve messages based on firstname and username
            results = (
                session_db.query(Chat.message)
                .filter(
                    Chat.id == chat_id,
                    Chat.chatname == chatname,
                    Chat.username == username,
                )
                .all()
            )

            # Extract the messages from the result
            messages = [json.loads(msg[0]) for msg in results]

            return jsonify({"messages": messages}), 200
        except Exception as e:
            print(e)
            # Handle exceptions and close the session
            return jsonify({"error": str(e)}), 500

        finally:
            # Close the session to release resources
            session_db.close()

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/get_chatnames_api", methods=["POST"])
def get_chat_messages():
    """
    Set session variables for a chat name and ID received from a POST request.

    This endpoint accepts a JSON payload with 'chatName' and 'chatId',
    setting them into session variables. This is typically used to store the
    current chat context for a user session.

    Request JSON structure:
    - { "chatName": "<name_of_the_chat>", "chatId": <id_of_the_chat> }

    Responses:
    - Returns a JSON object with a success message on success with a 200 status code.
    - On any exception during processing the request, returns an error with a 500 status code.

    Note:
    - This route is intended to be used for setting session context and does not interact with the database.
    """
    try:
        data = request.get_json()  # Get JSON data from the request body
        chat_name = data.get(
            "chatName"
        )  # Get the 'chatName' property from the JSON data
        chat_id = data.get("chatId")
        # Set session variable 'chatname' with the received chat_name
        session["chatname"] = chat_name
        session["chatid"] = chat_id

        return jsonify(
            {"message": "Chat name received and session variable set successfully"}
        ), 200

    except Exception as e:
        print(e)
        return jsonify({"error": "Failed to process the request"}), 500


@app.route("/get_response", methods=["GET", "POST"])
def get_response():
    """
    Endpoint to handle user interactions and manage session history, mode, and topic.

    This endpoint supports both GET and POST requests and is responsible for:
    - Initializing and maintaining a session history of user interactions.
    - Managing the session's state such as the current mode and topic.
    - Handling user input, passing it to the response mechanism, and providing the
      appropriate response back to the user.

    The user's input is expected in a JSON format with a key 'user_input'.

    Responses:
    - Returns a JSON object with the assistant's response and optionally includes PDF links, 
      names, page numbers, and distance (relevance) if the response length is 5.
    - Stores the interaction in a 'responses.txt' file for logging purposes.
    - Returns a JSON response with error messages if any issues are encountered during processing.

    Note:
    - The function utilizes a helper function `switch_mode_and_respond` for determining the 
      response based on the current mode and user input.
    - The session's history is limited to the most recent 3 interactions.
    - Specific commands (e.g., "/chat", "/search") trigger mode changes.
    """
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
                "distance": assistant_response[4],
            }
        )
        b = {
            "query": user_input,
            "asstresponse": assistant_response[0],
            "mode": session["mode"],
            "docs": {
                "doc_names": session["doc_names_temp"],
                "page_nums": session["page_nums"],
                "texts": session["texts"],
            },
            "model": cfg.MODEL_API + "::" + cfg.MODEL_PATH,
            "topic": session["topic"],
        }
        with open(
            os.path.join(cfg.PROJECT_FOLDER_PATH, "backend/venv/responses.txt"), mode="a" 
        ) as f:
            b = json.dumps(b)
            f.write(b + "\n")
        return a
    else:
        a = jsonify({"asstresponse": assistant_response})
        b = {
            "query": user_input,
            "asstresponse": assistant_response,
            "mode": session["mode"],
            "model": cfg.MODEL_API + "::" + cfg.MODEL_PATH,
            "topic": session["topic"],
        }
        with open(
            os.path.join(cfg.PROJECT_FOLDER_PATH, "backend/venv/responses.txt"), mode="a"
        ) as f:
            b = json.dumps(b)
            f.write(b + "\n")
        return a

def extract_query(output):
    # List of possible start markers
    start_markers = ['```html', '```json']
    end_marker = '```'
    
    # Initialize start_index and start_marker to None
    start_index = None
    start_marker = None

    # Check each start marker
    for marker in start_markers:
        index = output.lower().find(marker)
        if index != -1:
            start_index = index
            start_marker = marker
            break

    if start_index is not None:
        # Adjust the start_index to exclude the start_marker
        start_index += len(start_marker)
        
        # Extract the content from start_marker onwards
        content_after_start = output[start_index:]
        
        # Find the end of the code block
        end_index = content_after_start.find(end_marker)
        if end_index != -1:
            # Extract the content within the code block
            result_text = content_after_start[:end_index].strip()
        else:
            print(output)
            result_text = "The end marker was not found in the text."
    else:
        print(output)
        result_text = "None of the start markers were found in the text."

    return result_text

def switch_mode_and_respond(user_input, mode, history):
    """
    Determine the assistant's response based on the current mode and user input.

    Parameters:
    - user_input: The input string provided by the user.
    - mode: A string indicating the current mode of the assistant.
    - history: A list containing the history of user interactions within the session.

    Returns:
    - A string response from the assistant, or redirects to the relevant function based on the mode.

    This helper function processes special commands that might change the mode of interaction,
    clear the history, or set a new topic. If a special command is not detected, it delegates the
    response generation to a mode-specific function, denoted by 'mode_' prefix and the current mode.

    Note:
    - Special commands start with "/", "@", or are equal to "/help" or "/new".
    - This function directly modifies the session state.
    """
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
    elif user_input == "@sebi":
        session['topic'] = 'sebi'
        tex = ("Now you can ask your queries regarding SEBI circulars")
        return tex
    elif user_input == "@global":
        session["topic"] = "global"
        tex = "Now you can ask questions about any RBI guidelines"
        return tex
    elif user_input == "/info":
        metadata_dic = get_metadata_list()
        info = {} 
        platform_details = platform.platform() 
        info["platform details"] = platform_details 
        system_name = platform.system() 
        info["system name"] = system_name 
        processor_name = platform.processor() 
        info["processor name"] = processor_name 
        architecture_details = platform.architecture() 
        info["architectural detail"] = architecture_details
        # from prettytable import PrettyTable
        # t = PrettyTable(['Model', 'API'])
        # t.add_row([f'{cfg.MODEL_PATH}', f'{cfg.MODEL_API}'])
        keys = ["Model name", "Model API"]
        values = [model_name, cfg.MODEL_API]
        for key, value in info.items():
            keys.append(key)
            values.append(value)
        for key,value in metadata_dic.items():
            keys.append(key)
            values.append(value)
        headers = ["Key", "Value"]
        table_list = []
        for k, v in zip(keys, values):
            table_list.append([k, v])

        tab = tabulate(table_list, headers, tablefmt="html")
        print(tab)
        return tab
    else:
        res = eval("mode_" + mode)(user_input, history)
        return res


# --------------- Chat mode --------------------------


def mode_chat(user_input, history, *args, **kwargs):
    """
    Processes the user's input in chat mode and returns a conversational response.

    Parameters:
    - user_input: A string containing the user's query or statement.
    - history: A list of tuples representing the chat history. Each tuple contains the user's input and the assistant's response.
    - args: Additional positional arguments (unused in this function).
    - kwargs: Additional keyword arguments (unused in this function).

    Returns:
    - The assistant's response as a string.

    This function sends the user's input and chat history to a question-answering service, which returns a response based on the context of the conversation. The response is then appended to the chat history for future reference.
    """
    result = qa({"question": user_input, "chat_history": history})
    session["history"].append((user_input, result["answer"]))
    return result["answer"]


# --------------- Search mode --------------------------

def mode_search(user_input, history, *args, **kwargs):
    """
    Handles the user's input in search mode, performing document retrieval and response generation.

    Parameters:
    - user_input: A string containing the user's search query.
    - history: A list of tuples containing the history of user interactions within the session.
    - args: Additional positional arguments (unused in this function).
    - kwargs: Additional keyword arguments (unused in this function).

    Returns:
    - A tuple containing the assistant's response as text, URLs to the relevant PDFs, names of the documents, page numbers, and relevance distances.

    In search mode, this function:
    - Chooses the appropriate retriever based on the current topic.
    - Retrieves documents relevant to the user's query.
    - Records the time taken for retrieval.
    - Generates a response by sending the retrieved documents' content and the query to a language model.
    - Records the time taken for response generation.
    - Optionally performs PDF manipulation such as copying and highlighting based on the retrieved documents.

    Note:
    - The function expects certain session variables to be present (e.g., topic, doc_names, etc.).
    - PDF URLs are generated assuming the documents are served from a predefined URL pattern.
    """
    # --------- Retrieval -------------

    if session["topic"] == "Accounting Standards":
        ret = accounting_retriever
    elif session["topic"] == "Credit card":
        ret = creditcard_retriever
    elif session["topic"] == "Asset Liability Management":
        ret = asset_retriever
    elif session["topic"] == "Financial statements":
        ret = fin_retriever
    elif session['topic'] == "sebi":
        ret = sebi_retriever
    else:
        ret = global_retriever

    ret_start = time.perf_counter()
    ret_res = ret.retrieve(user_input)
    session["distances"] = ["{:.0%}".format(1 / math.exp(i)) for i in ret_res[1][0]]
    print(f"These are the distances{ret_res[1][0]}")
    session["ret_response"] = [dict(i) for i in ret_res[0]]
    ret_end = time.perf_counter()
    ret_total_time = ret_end - ret_start
    print(f"Total time for retrieval is {ret_total_time}")

    session["texts"] = [i["page_content"] for i in session["ret_response"]]
    session["context"] = "\n".join(session["texts"])
    session["page_nums"] = [
        i["metadata"]["page_num"] + 1 for i in session["ret_response"]
    ]
    session["doc_names_temp"] = [
        i["metadata"]["doc_name"] for i in session["ret_response"]
    ]
    session["doc_paths"] = [
        os.path.join(pdf_folder_path, i + ".pdf") for i in session["doc_names_temp"]
    ]
    

    # --------- Generation -------------

    llm_start = time.perf_counter()
    session["llm_response"] = llm_chain(
        inputs={"context": session["context"], "question": user_input}
    )
    llm_end = time.perf_counter()
    llm_total = llm_end - llm_start
    print(f"Total time for generation is {llm_total}")

    session["history"] = [(user_input, session["llm_response"]["text"])]
    if session["topic"] == "global":
        session["doc_names"] = [
        doc_links[int(i)]["doc_name"] for i in session["doc_names_temp"]
        ]
        save_paths = [
            os.path.join(cfg.PROJECT_FOLDER_PATH, f"tmp/{i}.pdf")
            for i in session["doc_names_temp"]
        ]
        # save_path = f"/home/atharva_inamdar/bankereaze/backend/venv/tmp/{session['doc_names_temp'][0]}.pdf"
        # tmp_path = 
        save_path = os.path.join(cfg.PROJECT_FOLDER_PATH, f"tmp/{session['doc_names_temp'][0]}.pdf")
        for i, j in zip(session["doc_paths"], save_paths):
            shutil.copyfile(i, j)
        # shutil.copyfile(session['doc_paths'][0], save_path)
        session["pdf_url"] = [
            f"{cfg.DOMAIN_NAME}:8000/tmp/{i}.pdf#page={j}"
            for i, j in zip(session["doc_names_temp"], session["page_nums"])
        ]
        if cfg.MODEL_PATH == "gpt-4-1106-preview":
            session["llm_response"]["text"] = extract_query(session["llm_response"]["text"])
        return (
            session["llm_response"]["text"],
            session["pdf_url"],
            session["doc_names"],
            session["page_nums"],
            session["distances"],
        )
    elif session['topic'] == 'sebi':
        session['doc_names'] = [
            i['metadata']['subject'] for i in session['ret_response']
        ]
        session["doc_paths"] = [
        os.path.join(sebi_pdf_folder_path, i + ".pdf") for i in session["doc_names_temp"]
        ]
        save_paths = [
            os.path.join(cfg.PROJECT_FOLDER_PATH, f"tmp/{i}.pdf") 
            for i in session["doc_names_temp"]
        ]
        save_path = os.path.join(cfg.PROJECT_FOLDER_PATH, f"tmp/{session['doc_names_temp'][0]}.pdf") 
        for i, j in zip(session["doc_paths"], save_paths):
            shutil.copyfile(i, j)
        # shutil.copyfile(session['doc_paths'][0], save_path)
        session["pdf_url"] = [
            f"{cfg.DOMAIN_NAME}:8000/tmp/{i}.pdf#page={j}"
            for i, j in zip(session["doc_names_temp"], session["page_nums"])
        ]
        if cfg.MODEL_PATH == "gpt-4-1106-preview":
            session["llm_response"]["text"] = extract_query(session["llm_response"]["text"])
        return (
            session["llm_response"]["text"],
            session["pdf_url"],
            session["doc_names"],
            session["page_nums"],
            session["distances"],
        )
    else:
        session["doc_names"] = [
        doc_links[int(i)]["doc_name"] for i in session["doc_names_temp"]
        ]
        session["input_pdf_names"] = session["doc_paths"]
        session["output_pdf_filenames"] = [
            f"output_{str(uuid.uuid4())}.pdf"
            for _ in range(len(session["input_pdf_names"]))
        ]
        tmp_folder = os.path.join(cfg.PROJECT_FOLDER_PATH, "tmp")
        session["pdf_url"] = [
            f"{cfg.DOMAIN_NAME}:8000/tmp/{i}#page={j}"
            for i, j in zip(session["output_pdf_filenames"], session["page_nums"])
        ]
        session["pdf_paths"] = [
            os.path.join(tmp_folder, i) for i in session["output_pdf_filenames"]
        ]
        session["text_instances"] = [
            list(i["metadata"]["coordinates"]) for i in session["ret_response"]
        ]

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
        if cfg.MODEL_PATH == "gpt-4-1106-preview":
            session["llm_response"]["text"] = extract_query(session["llm_response"]["text"])
        return (
            session["llm_response"]["text"],
            session["pdf_url"],
            session["doc_names"],
            session["page_nums"],
            session["distances"],
        )


# --------------- Checklist feature --------------------------


def mode_checklist(history, *args, **kwargs):
    """
    Converts the latest response in the history into a checklist format.

    Parameters:
    - history: A list of tuples representing the chat history. Each tuple contains the user's input and the assistant's response.
    - args: Additional positional arguments (unused in this function).
    - kwargs: Additional keyword arguments (unused in this function).

    Returns:
    - The result of the conversion to a checklist format, which could be a string or some structured data.

    The function uses a predefined prompt template to guide the conversion process and passes the last response from the history to a language model chain designed for checklist conversion. It returns the formatted checklist or an error message if the conversion is not possible.

    Exceptions:
    - Catches and prints any exceptions that occur during the prediction process and returns an apology string indicating no checklist conversion is possible.
    """
    prompt = PromptTemplate(template=checklist_template, input_variables=["text"])
    llm_chain = LLMChain(prompt=prompt, llm=llm)
    try:
        res = llm_chain.predict(text=history[-1][1])
        return res
    except Exception as e: 
        print(e)
        return "Sorry you have nothing to convert to checklist"


# --------------- Highlight feature --------------------------


def highlight_chunk(text_instances, pdf_path, save_path, page_number):
    """
    Highlights given text instances in a PDF and saves the updated PDF.

    Parameters:
    - text_instances: A list of instances where each instance is a list of coordinates defining the area to highlight on the PDF page.
    - pdf_path: A string representing the file path to the original PDF that needs to be annotated.
    - save_path: A string representing the file path where the annotated PDF will be saved.
    - page_number: An integer representing the page number in the PDF where the highlights should be applied.

    Returns:
    - A string representing the file path to the annotated and saved PDF.

    This function opens the specified PDF and applies highlight annotations to the provided text instances on the specified page number. After annotating, it saves the updated PDF to the given save path. It uses the PyMuPDF library (imported as `fitz`) to handle PDF manipulation.

    Note:
    - The `garbage` parameter in doc.save() collects redundant objects and the `deflate` parameter applies compression to reduce file size.
    """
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
    MATCH (c:Circulars {{normalized_name: '{context}'}})
    MATCH (c)-[:has_title]->(c_title)
    MATCH (c)-[r:refers_to]->(n)
    OPTIONAL MATCH (n)-[:has_title]->(n_title)
    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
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
                    "norm_name": record["NormName"],
                    "CurrSubject": record['CircularSubject']
                }
                if record['Date'] is None:
                    #return_references += f"Referred document: {record['Name']}, Year: {record['Year']}, Specific part: {specific_part}, Explanation : {Explanation} <br> "
                    referred_document = {
                    "document": record["Name"],
                    "date": record["Year"],
                    "norm_name": record["ChangeNormName"],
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
                    "norm_name": record["ChangeNormName"],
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
    MATCH (c:Circulars {{normalized_name: '{context}'}})
    MATCH (c)-[:has_title]->(c_title)
    MATCH (c)-[d:makes_changes_to]->(n)
    OPTIONAL MATCH (n)-[:has_title]->(n_title)
    RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
    n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName, 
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
                    "norm_name": record["NormName"],
                    "CurrSubject": record['CircularSubject']
                }
                if record['Date'] is None:
                    #return_changes += f"Changed document: {record['Name']}, Year: {record['Year']}, Change: {Change}, Portion : {Portion} <br> "
                    change_documents = {
                    "document": record["Name"],
                    "date": record["Year"],
                    "explanation": Explanation,
                    "norm_name": record["ChangeNormName"],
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
                    "norm_name": record["ChangeNormName"],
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
    redirect_uri=f"{cfg.DOMAIN_NAME}/authorize",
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
    """
    Initiate the user login process.

    This route sets up the session properties and redirects the user to Google's OAuth consent page.

    Returns:
         The redirection response to Google's OAuth 2.0 consent page.
    """
    app.config["SESSION_COOKIE_NAME"] = "google-login-session"
    app.config["SESSION_PERMANENT"] = True
    google = oauth.create_client("google")  # create the google oauth client
    redirect_uri = url_for("authorize", _external=True)
    return google.authorize_redirect(redirect_uri)


@app.route("/authorize")
def authorize():
    """
    Handle the OAuth 2.0 authorization and obtain the user's profile.

    This route is the callback endpoint for the OAuth process. It exchanges the authorization code
    for an access token, fetches the user's profile information, saves it in the session, and 
    redirects to the chat page.

    Returns:
         The redirection response to the chat interface of the application.
    """
    google = oauth.create_client("google")  # create the google oauth client
    token = (
        google.authorize_access_token()
    )  # Access token from google (needed to get user info)
    resp = google.get("userinfo")  # userinfo contains stuff u specificed in the scrope
    user_info = resp.json()
    user = oauth.google.userinfo() 
    print(user)
    # uses openid endpoint to fetch user info

    # Here you use the profile/user data that you got and query your database find/register the user
    # and set ur own data in the session not the profile from google
    session["profile"] = user_info
    session["authenticated"] = True
    session["token"] = token
    session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
    chat_uri = url_for("chat", _external=True)
    print("Redirecting to chat ... ", chat_uri)
    return redirect(chat_uri)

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
    """
    Log the user out by clearing the session.

    This route clears the session data, which includes the user's authentication and profile information.

    Returns:
        flask.Response: A JSON response indicating the session has been cleared and status code 200.
    """
    session.clear()

    return jsonify({"message": "session cleared"}), 200



# # Store sign-up details in a CSV file
# def store_signup_details(name, email, password):
#     print("storing")
#     with open("signup_details.csv", mode="a", newline="") as file:
#         writer = csv.writer(file)
#         writer.writerow([name, email, password])


# # Authenticate login details
# def authenticate_login(email, password):
#     with open("signup_details.csv", mode="r") as file:
#         reader = csv.reader(file)
#         for row in reader:
#             if row[1] == email and row[2] == password:
#                 return True
#         return False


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
