import transformers 
import timeit
import config as cfg
from model import get_model, get_tokenizer
from prompts import PROMPT1, PROMPT_RAG

## hugging face pipeline in langchain 
from langchain.llms import HuggingFacePipeline

## Libraries for converstaional agent 
from langchain.prompts.prompt import PromptTemplate
from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferMemory

## Libraries for RAG 
from langchain.chains import RetrievalQA
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS

## Loading the llama2 (model and tokenizer)
model = get_model(cfg.MODEL_PATH, cfg.HF_TOKEN)
tokenizer = get_tokenizer(cfg.MODEL_PATH, cfg.HF_TOKEN)

hf_pipe = transformers.pipeline(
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

# Building a normal conversational agent
conversation = ConversationChain(
    prompt=PROMPT1,
    llm=llm,
    verbose=True,
    memory=ConversationBufferMemory(ai_prefix="Compliance Assistant", k = 4),
)

# Building the RAG BOT 
## defining the vectordb
embeddings = HuggingFaceEmbeddings(model_name = cfg.EMB_MODEL_NAME)
vectordb = FAISS.load_local(cfg.DB_FAISS_PATH, embeddings)
## defining the prompt for RAG 
prompt = PROMPT_RAG
## definign the rag bot 
rag_bot = RetrievalQA.from_chain_type(
    llm = llm,
    chain_type = 'stuff',
    retriever = vectordb.as_retriever(search_kwargs = {'k': cfg.VECTOR_COUNT}),
    return_source_documents = cfg.RETURN_SOURCE_DOCUMENTS,
    chain_type_kwargs = {'prompt' : prompt}
)

def conversation():
    print("Chatbot: Hello! I am a simple chatbot. Type 'bye' to exit.")
    while True:
        user_input = input("Please type your query here --> ")
        if user_input.lower() == "bye":
            print("Chatbot: Goodbye!")
            break

        response = conversation(user_input)
        print("Chatbot:", response['response'])


if __name__ == "__main__":
#    conversation()
    parser = argparse.ArgumentParser()
    parser.add_argument('input',
                        type = str,
                        default = 'What is a contract?',
                        help = 'Enter the query you have')

    
    args = parser.parse_args()

    # Setup dbqa 
    start = timeit.default_timer()
    response = rag_bot({'query' : args.input})
    end = timeit.default_timer()

    print(f'\nAnswer: {response["result"]}')
    print("="*50)
    source_docs = response['source_documents']
    for i, doc in enumerate(source_docs):
        print(f'\nSource Document {i+1}\n')
        print(f'Source Text: {doc.page_content}')
        print(f'Document Name: {doc.metadata["source"]}')
        print(f'Page Number: {doc.metadata["page"]}\n')
        print('='* 60)

    print(f"Time to retrieve response: {end - start}")
