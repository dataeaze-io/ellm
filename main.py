import transformers 

from model import get_model, get_tokenizer 
from config import HF_TOKEN, MODEL_PATH
from prompts import PROMPT1

from langchain.prompts.prompt import PromptTemplate
from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferMemory
from langchain.llms import HuggingFacePipeline

model = get_model(MODEL_PATH, HF_TOKEN)
tokenizer = get_tokenizer(MODEL_PATH, HF_TOKEN)

hf_pipe = transformers.pipeline(
    model=model, tokenizer=tokenizer,
    return_full_text=True,  # langchain expects the full text
    task='text-generation',
    #stopping_criteria=stopping_criteria,  # without this model rambles during chat
    temperature=0.0,  # 'randomness' of outputs, 0.0 is the min and 1.0 the max
    max_new_tokens=512,  # mex number of tokens to generate in the output
    repetition_penalty=1.1  # without this output begins repeating
)

llm = HuggingFacePipeline(pipeline = hf_pipe)

conversation = ConversationChain(
    prompt=PROMPT1,
    llm=llm,
    verbose=True,
    memory=ConversationBufferMemory(ai_prefix="Compliance Assistant", k = 4),
)

def main():
    print("Chatbot: Hello! I am a simple chatbot. Type 'bye' to exit.")
    while True:
        user_input = input("Please type your query here --> ")
        if user_input.lower() == "bye":
            print("Chatbot: Goodbye!")
            break

        response = conversation(user_input)
        print("Chatbot:", response['response'])


if __name__ == "__main__":
  main()