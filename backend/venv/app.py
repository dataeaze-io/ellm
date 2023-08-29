from flask import Flask, redirect, url_for, session,jsonify,request
from authlib.integrations.flask_client import OAuth
import transformers
from torch import cuda, bfloat16
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import os
import transformers
import config as cfg
from model import get_model, get_tokenizer
from torch import cuda, bfloat16
from langchain.llms import HuggingFacePipeline
import csv
from datetime import timedelta
import pathlib

# decorator for routes that should be accessible only by logged in users
from auth_decorator import login_required
## Libraries for RAG
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from prompts import PROMPT_RAG

app = Flask(__name__)
app.secret_key = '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k8B'
oauth = OAuth(app)
app.config['SESSION_COOKIE_NAME'] = 'google-login-session'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=5)

def allow_cors(response):
    response.headers['Access-Control-Allow-Origin'] = '*' 
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'  # Add Content-Type header
    return response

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

app.after_request(allow_cors)

oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id="209037928861-4knb0krv7s079lj3n48nohclctq7mnrn.apps.googleusercontent.com",
    client_secret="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",
    access_token_url='https://accounts.google.com/o/oauth2/token',
    access_token_params=None,
    authorize_url='https://accounts.google.com/o/oauth2/auth',
    redirect_uri = 'http://bankereaze.chat/authorize',
    authorize_params=None,
    api_base_url='https://www.googleapis.com/oauth2/v1/',
    userinfo_endpoint='https://openidconnect.googleapis.com/v1/userinfo',  # This is only needed if using openId to fetch user info
    client_kwargs={'scope': 'openid email profile'},
    jwks_uri = "https://www.googleapis.com/oauth2/v3/certs"

)


@app.route('/')
@login_required
def hello_world():
    email = dict(session)['profile']['email']
    return f'Hello, you are logge in as {email}!'


@app.route('/login', methods=['GET','POST'])
def login():
    google = oauth.create_client('google')  # create the google oauth client
    redirect_uri = url_for('authorize',  _external=True)
    return google.authorize_redirect(redirect_uri)


@app.route('/authorize')
def authorize():
    google = oauth.create_client('google')  # create the google oauth client
    token = google.authorize_access_token()  # Access token from google (needed to get user info)
    resp = google.get('userinfo')  # userinfo contains stuff u specificed in the scrope
    user_info = resp.json()
    user = oauth.google.userinfo()  # uses openid endpoint to fetch user info
    # Here you use the profile/user data that you got and query your database find/register the user
    # and set ur own data in the session not the profile from google
    session['profile'] = user_info
    session.permanent = True  # make the session permanant so it keeps existing after broweser gets closed
    return redirect(f'http://bankereaze.chat:3000/chat')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(f'http://bankereaze.chat:3000')
# Store sign-up details in a CSV file
def store_signup_details(name, email, password):
    print("storing")
    with open('signup_details.csv', mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([name, email, password])

# Authenticate login details
def authenticate_login(email, password):
    with open('signup_details.csv', mode='r') as file:
        reader = csv.reader(file)
        for row in reader:
            if row[1] == email and row[2] == password:
                return True
        return False

@app.route('/signup', methods=['POST'])
def signup():

    data = request.json
    name = data['name']
    email = data['email']
    password = data['password']
    print(data)
    store_signup_details(name, email, password)
    
    return jsonify({'message': 'Sign-up successful'})

@app.route('/logindb', methods=['POST'])
def logindb():
    data = request.json
    email = data['email']
    password = data['password']
    print(data)
    
    if authenticate_login(email, password):
        print("sucess")
        return jsonify({'message': 'Login successful'})
    else:
        print("fail")
        return jsonify({'message': 'Invalid login credentials'})



if __name__ == '__main__':
    app.run(debug=True)
