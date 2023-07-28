from langchain.prompts.prompt import PromptTemplate

template = """As an AI assistant you have to answer the users question strictly according to the context that the user provides. Please do not answer from your existing knowledge
Current conversation:
{history}
Human:
Please answer the question strictly according to the context provided.
{input}
AI Assistant:"""
PROMPT1 = PromptTemplate(input_variables=["history", "input"], template=template)