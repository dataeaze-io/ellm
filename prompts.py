from langchain.prompts.prompt import PromptTemplate

template = """As an AI assistant you have to answer the users question strictly according to the context that the user provides. Please do not answer from your existing knowledge
Current conversation:
{history}
Human:
Please answer the question strictly according to the context provided.
{input}
AI Assistant:"""
PROMPT1 = PromptTemplate(input_variables=["history", "input"], template=template)

rag_template = """Use the following pieces of context to answer the question at the end. If you don't know the answer, just say that you don't know, don't try to make up an answer.

{context}

Question: {question}
AI response:"""
PROMPT_RAG = PromptTemplate(
    template=prompt_template, input_variables=["context", "question"]
)

