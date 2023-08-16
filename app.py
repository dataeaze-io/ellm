import transformers
import config as cfg 
import streamlit as st
from model import get_model, get_tokenizer
from torch import cuda, bfloat16
from langchain.llms import HuggingFacePipeline
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM

## Libraries for RAG 
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from prompts import PROMPT_RAG
# Add logo image to the left of the title with reduced width
#logo = st.image("dataease-logo.png", use_column_width=False, width=100)  # Adjust the width as needed

# Set title with reduced font size
st.markdown("<h1 style='font-size:22px;'>RBI Credit Card compliance assistant</h1>", unsafe_allow_html=True)

# Set subheader with reduced font size
st.markdown("<h2 style='font-size:14px;'>Ask your query about Credit Card compliance, we will get the best relevant compliance guideline from RBI</h2>", unsafe_allow_html=True)

@st.cache_resource
def initialize_custom_model(): 
    model = get_model(cfg.MODEL_PATH, cfg.HF_TOKEN)
    tokenizer = get_tokenizer(cfg.MODEL_PATH, cfg.HF_TOKEN)

    hf_pipe = pipeline(
    model=model, 
    tokenizer=tokenizer,
    return_full_text=True,  # langchain expects the full text
    task='text-generation',
    #stopping_criteria=stopping_criteria,  # without this model rambles during chat
    temperature=0.0,  # 'randomness' of outputs, 0.0 is the min and 1.0 the max
    max_new_tokens=512,  # mex number of tokens to generate in the output
    repetition_penalty=1.1  # without this output begins repeating
    )

    llm = HuggingFacePipeline(pipeline = hf_pipe)

    embeddings = HuggingFaceEmbeddings(model_name = cfg.EMB_MODEL_NAME)
    vectordb = FAISS.load_local(cfg.DB_FAISS_PATH, embeddings)

    prompt = PROMPT_RAG

    rag_bot = RetrievalQA.from_chain_type(
    llm = llm,
    chain_type = 'stuff',
    retriever = vectordb.as_retriever(search_kwargs = {'k': cfg.VECTOR_COUNT}),
    return_source_documents = cfg.RETURN_SOURCE_DOCUMENTS,
    chain_type_kwargs = {'prompt' : prompt}
    )
    
    return rag_bot

bot = initialize_custom_model()

def generate_response(user_input):
      response = bot({'query' : user_input})
      print(response['result'])
      return response['result']

if 'messages' not in st.session_state:
      st.session_state.messages = []
user_input = st.text_input("You:") 

if 'messages' not in st.session_state:
      st.session_state.messages = []

user_input = st.chat_input("You:")

if user_input:
   response = bot({'query' : user_input})
   st.write("Assistant:", response)