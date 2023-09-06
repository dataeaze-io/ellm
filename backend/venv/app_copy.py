from flask import Flask, redirect, url_for, session, jsonify, request
from authlib.integrations.flask_client import OAuth
import rich
import sys
import os
import pandas as pd

from rich.prompt import Prompt
from rich.markdown import Markdown
from rich.console import Console
from rich.markdown import Markdown
from rich import print

import transformers
from torch import cuda, bfloat16
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import os
import json

import transformers
import config as cfg
from model import get_model, get_tokenizer

from langchain.llms import HuggingFacePipeline
import csv
from datetime import timedelta
import pathlib

import uuid
import fitz

# decorator for routes that should be accessible only by logged in users
from auth_decorator import login_required

# Libraries for RAG
from langchain import LLMChain
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from langchain.chains.qa_with_sources import load_qa_with_sources_chain
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts.prompt import PromptTemplate
from langchain.llms import VLLM
from prompts import rag_template, template, markdown_template, checklist_template
from werkzeug.middleware.proxy_fix import ProxyFix
from langchain.llms import HuggingFaceTextGenInference
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler

app = Flask(__name__)
app.secret_key = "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k8B"
oauth = OAuth(app)
app.config["SESSION_COOKIE_NAME"] = "google-login-session"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=5)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)


def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers[
        "Access-Control-Allow-Headers"
    ] = "Content-Type"  # Add Content-Type header
    return response


def initialize_custom_model():
    #    model = get_model(cfg.MODEL_PATH, cfg.HF_TOKEN)
    #    tokenizer = get_tokenizer(cfg.MODEL_PATH, cfg.HF_TOKEN)
    #    hf_pipe = pipeline(
    #        model=model,
    #        tokenizer=tokenizer,
    #        return_full_text=True,  # langchain expects the full text
    #        task="text-generation",
    #        # stopping_criteria=stopping_criteria,  # without this model rambles during chat
    #        temperature=0.01,  # 'randomness' of outputs, 0.0 is the min and 1.0 the max
    #        max_new_tokens=512,  # mex number of tokens to generate in the output
    #        repetition_penalty=1.1,  # without this output begins repeating
    #    )

    #    llm = HuggingFacePipeline(pipeline=hf_pipe)

    # llm = HuggingFaceTextGenInference(
    #     inference_server_url="http://localhost:8000/",
    #     max_new_tokens=512,
    #     top_k=10,
    #     top_p=0.95,
    #     typical_p=0.95,
    #     temperature=0.01,
    #     repetition_penalty=1.03,
    #     streaming=True,
    # )

    llm = VLLM(
        model="meta-llama/Llama-2-7b-chat-hf",
        trust_remote_code=True,  # mandatory for hf models
        max_new_tokens=512,
        # top_k=10,
        # top_p=0.95,
        temperature=0.01,
        repetition_penalty=1.1,
    )

    print("model loaded")
    embedding_model = HuggingFaceEmbeddings(model_name=cfg.EMB_MODEL_NAME)
    vectordb = FAISS.load_local(cfg.DB_FAISS_PATH, embedding_model)
    vectordb_accounting = FAISS.load_local(cfg.ACC_PATH, embedding_model)
    vectordb_investemt = FAISS.load_local(cfg.IP_PATH, embedding_model)
    vectordb_capital = FAISS.load_local(cfg.CR_PATH, embedding_model)
    print("embeddings loaded")
    return llm, vectordb, vectordb_accounting, vectordb_investemt, vectordb_capital


initialize = initialize_custom_model()
llm = initialize[0]
vectordb = initialize[1]
vectordb_accounting = initialize[2]
vectordb_investemt = initialize[3]
vectordb_capital = initialize[4]

with open("doc_links.json", mode="r") as f:
    doc_links = f.readlines()[1:-2]
    doc_links = [eval(eval(i)[0]) for i in doc_links]


@app.route("/get_response", methods=["GET", "POST"])
def get_response():
    # global mode, history
    session.permanent = True
    # session["history"] = []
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

    # if user_input.startswith("/"):
    #     user_input = user_input[1:]

    assistant_response = switch_mode_and_respond(
        user_input, session["mode"], session["history"]
    )

    a = jsonify({"asstresponse": assistant_response})
    return a


def switch_mode_and_respond(user_input, mode, history):
    if mode == user_input[1:]:
        res = f"**You are already in {mode} mode**"
        return res
    elif user_input == "/chat":
        res = f"**Now you are in chat mode**"
        session["mode"] = "chat"
        return res
    elif user_input == "/search":
        res = f"""**You are in search mode**"""
        session["mode"] = "search"
        return res
    elif user_input == "/checklist":
        res = respond(user_input, "checklist", history)
        return res
    elif user_input == "/new":
        session["history"] = []
        print("cleared history")
        session["mode"] = "search"
        print("Switched to search mode")
        session["topic"] = "global"
        print("topic mode set to global")
        return "**You have started a new chat with search mode**"
    elif user_input == "/help":
        tex = """1. **/search**: Enter in search mode\n2. **/chat**: Enter in chat mode\n3. **/checklist**: Get a checklist for your recent response\n4. **/new**: Clear history and start a new chat\n\n*You can also type the following to enter into a specific topic mode or continue in normal search mode*\n1) @Accounting Standards\n2) @Investment Portfolio\n3) @Capital Regulations"""
        return tex
    elif user_input == "@Accounting Standards":
        session["topic"] = "Accounting Standards"
        tex = "Now you can ask your query about Accounting Standard guidelines prescribed by RBI"
        return tex
    elif user_input == "@Investment Portfolio":
        session["topic"] = "Investment Portfolio"
        tex = "Now you can ask your query about Investment Portfolio guidelines prescribed by RBI"
        return tex
    elif user_input == "@Capital Regulations":
        session["topic"] = "Capital Regulations"
        tex = "Now you can ask your query about Captal regulation guidelines prescribed by RBI"
        return tex
    else:
        res = respond(user_input, mode, history)
        return res


def respond(user_input, mode, history):
    response = eval("mode_" + mode)(user_input, history)
    return response
    # print(f'Doing the operation according to {mode} with history: {history}')


def mode_chat(user_input, history, *args, **kwargs):
    qa = ConversationalRetrievalChain.from_llm(
        llm,
        vectordb.as_retriever(
            search_kwargs={"k": 5}, return_source_documents=cfg.RETURN_SOURCE_DOCUMENTS
        ),
    )
    result = qa({"question": user_input, "chat_history": history})
    session["history"].append((user_input, result["answer"]))
    return result["answer"]


def mode_search(user_input, history, *args, **kwargs):
    if session["topic"] == "Capital Regulations":
        vector = vectordb_capital
    elif session["topic"] == "Accounting Standards":
        vector = vectordb_accounting
    elif session["topic"] == "Investment Portfolio":
        vector = vectordb_investemt
    else:
        vector = vectordb
    prompt = PromptTemplate(
        template=rag_template, input_variables=["context", "question"]
    )
    rag_bot = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector.as_retriever(search_kwargs={"k": 5}),
        return_source_documents=cfg.RETURN_SOURCE_DOCUMENTS,
        chain_type_kwargs={"prompt": prompt},
    )
    print(user_input)
    response = rag_bot(user_input)
    session["history"] = [((user_input, response["result"]))]
    # dic = {# "assistant": response["result"],
    #     "doc_name": response["source_documents"][0].metadata["source"],
    #     "page_no": response["source_documents"][0].metadata["page"],
    #     }
    print(response)
    file_names = [
        os.path.basename(i.metadata["source"]) for i in response["source_documents"]
    ]
    page_nums = [(i.metadata["page"]) for i in response["source_documents"]]
    pdf_path = os.path.join(os.getcwd(), "pdf")
    pdf_paths = [os.path.join(pdf_path, i) for i in file_names]
    print(pdf_paths)
    file_ids = [os.path.splitext(i)[0] for i in file_names]
    print(file_ids)
    file_ids = [int(i) for i in file_ids]
    doc_names = [doc_links[i]["doc_name"] for i in file_ids]
    print(doc_names)
    pdf_links = [doc_links[i]["pdf_link"] for i in file_ids]
    print(pdf_links)
    mark_links = [f"[link]({i})" for i in pdf_links]

    return (
        f"#### {response['result']}"
        + "\n\n"
        + "---"
        + "\n\n"
        + f"*Please refer to the page no. `{page_nums[0]}` of {mark_links[0]} for any further verification*"
        # + "Document name "
        # + doc_name
        # + "\n\n"
        # + "Page number "
        # + page_no
        # + "\n\n"
        # + mark_link
        #
    )
    # response = f"{user_input}"'
    dic = {
        "Answer": response["result"],
        "Document name": os.path.basename(
            response["source_documents"][0].metadata["source"]
        ),
        "Page number": str(response["source_documents"][0].metadata["page"]),
    }
    links = [
        "https://drive.google.com/file/d/1psEp8xLA2EADBk6S7qftNg-tl4lgkcqa/view?usp=drive_link",
        "https://drive.google.com/file/d/1nx4qCvP1Zb-S4kQThacvWS7MuLJe1DbZ/view?usp=sharing",
        "https://drive.google.com/file/d/1E_sqmLt8BlNESiGoAaB8DG5ceDiwArlq/view?usp=drive_link",
        "https://drive.google.com/file/d/1YmWLMWNcprdb0BKdXrfHjlBt-AbFjybN/view?usp=drive_link",
        "https://drive.google.com/file/d/1St2UOkOc4lnKo3jktVo1y_FYPZ46KBl8/view?usp=drive_link",
        "https://drive.google.com/file/d/1H3_e0wD1VN8rgBAWYtOcqyhDY8J34Tpm/view?usp=drive_link",
        "https://drive.google.com/file/d/1Os53XILyzOC-ugEL3_pNv521olj6dA4U/view?usp=drive_link",
        "https://drive.google.com/file/d/1ceOVwbMdF7KiMNoz-9x87thQft_m8UVT/view?usp=drive_link",
        "https://drive.google.com/file/d/1BKokeSXLwS0pN69lpzDmFbvy4t4wp2eB/view?usp=drive_link",
        "https://drive.google.com/file/d/1Z8naDO3OlnSF5nRDy31KSF-TbW1ITbaF/view?usp=drive_link",
    ]
    docs = [
        "Use of Credit Cards 2002.pdf",
        "Credit Card business of banks 2001.pdf",
        "kkc 20019.pdf",
        "Use of International Credit Cards abroad 2003.pdf",
        "GCC 2014.pdf",
        "Issue of International Credit Cards to NonResident Indians 2002.pdf",
        "Credit Card Operations of banks 2005.pdf",
        "Kisan Credit Card (KCC) Scheme 2019.pdf",
        "Credit Card Operations of Banks RRBs 2008.pdf",
        "Revised General Credit Card (GCC) Scheme 2013.pdf",
    ]
    map = dict(zip(docs, links))
    doc_name = os.path.basename(response["source_documents"][0].metadata["source"])
    link = map.get(doc_name)
    mark_link = f"[{doc_name}]({link})"
    page_no = str(response["source_documents"][0].metadata["page"] + 1)
    # df = pd.DataFrame.from_dict([dic])
    # table = df.to_markdown()
    # return "This is a table to be rendered\n\n" + table
    download_pdf_from_google_drive(link)
    doc_chunk = response["source_documents"][0].page_content
    print(doc_chunk)
    unique_filename = f"output_{str(uuid.uuid4())}.pdf"
    session["output_pdf_filename"] = unique_filename
    tmp_folder = "/tmp"
    pdf_path = os.path.join(tmp_folder, unique_filename)
    doc = fitz.open("downloaded.pdf")

    for page in doc:
        ### SEARCH

        text_instances = page.search_for(doc_chunk)
        print(text_instances)
        print(f"Page {page.number} - Found {len(text_instances)} instances")
        ### HIGHLIGHT
        for inst in text_instances:
            highlight = page.add_highlight_annot(inst)
            highlight.update()

    ### OUTPUT
    doc.save(pdf_path, garbage=4, deflate=True, clean=True)
    pdf_url = f"[{doc_name}](http://bankereaze.chat:8000/tmp/{os.path.basename(session['output_pdf_filename'])}#page={page_no})"
    # gauth = GoogleAuth()
    # gauth.LocalWebserverAuth()
    # drive = GoogleDrive(gauth)

    # file1 = drive.CreateFile({'title': 'highlighted_pdf.pdf'})
    # file1.Upload()
    return (
        f"#### {response['result']}"
        + "\n\n"
        + "---"
        + "\n\n"
        + f"*Please refer to the page no. `{page_no}` of {pdf_url} for any further verification*"
        # + "Document name "
        # + doc_name
        # + "\n\n"
        # + "Page number "
        # + page_no
        # + "\n\n"
        # + mark_link
        #
    )
    return table


import requests


def download_pdf_from_google_drive(gdrive_link):
    # Parse the Google Drive file ID from the URL
    file_id = gdrive_link.split("/")[-2]

    # Create the download URL
    download_url = f"https://drive.google.com/uc?id={file_id}"
    unique_filename = f"output_{str(uuid.uuid4())}.pdf"
    tmp_folder = "/tmp"
    pdf_path = os.path.join(tmp_folder, unique_filename)
    # Download the PDF
    response = requests.get(download_url)
    with open(pdf_path, "wb") as f:
        f.write(response.content)


def mode_checklist(user_input, history, *args, **kwargs):
    prompt = PromptTemplate(template=checklist_template, input_variables=["text"])
    llm_chain = LLMChain(prompt=prompt, llm=llm)
    try:
        res = llm_chain.predict(text=history[-1][1])
        return res
    except:
        return "Sorry you have nothing to convert to checklist"


#        app.logger.info('func calling')
#        user_input = request.json['user_input']
#        mode = 'search'
#        history = []
#        while True:
#                           if user_input.startswith("/"):
#                                        user_input= user_input[1:]
#                           assistant_response, mode, history = switch_mode_and_respond(user_input, mode, history)
#                           yield jsonify(assistant_response)
# Generate assistant's response using the custom model and pipeline
# assistant_response = bot({"query": user_input})
# print(assistant_response["result"])
# doc_name = os.path.basename(assistant_response["source_documents"][0].metadata["source"])
# page_no = assistant_response["source_documents"][0].metadata["page"]
# return jsonify({
#       'asstresponse': assistant_response["result"],
#           'doc_name': doc_name,
#               'page_no': page_no
#                 })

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
    session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
    return redirect(f"http://bankereaze.chat:3000/chat")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(f"http://{external_ip}:3000")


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


@app.route("/signup", methods=["POST"])
def signup():
    data = request.json
    name = data["name"]
    email = data["email"]
    password = data["password"]
    print(data)
    store_signup_details(name, email, password)

    return jsonify({"message": "Sign-up successful"})


@app.route("/logindb", methods=["POST"])
def logindb():
    data = request.json
    email = data["email"]
    password = data["password"]
    print(data)

    if authenticate_login(email, password):
        print("sucess")
        return jsonify({"message": "Login successful"})
    else:
        print("fail")
        return jsonify({"message": "Invalid login credentials"})


if __name__ == "__main__":
    app.config["SESSION_TYPE"] = "null"
    # sess.init_app(app)
    app.debug = True
    app.run()
