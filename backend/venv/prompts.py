# ---- Template 1 ----
template = """As an AI assistant you have to answer the users question strictly according to the context that the user provides. Please do not answer from your existing knowledge
Current conversation:
{history}
Human:
Please answer the question strictly according to the context provided.
{input}
AI Assistant:"""

# ---- Template 2 ----
rag_template = """Use the following pieces of context to answer the question at the end. Don't try to make up an answer.

{context}

Question: {question}
Answer in one sentence:"""
