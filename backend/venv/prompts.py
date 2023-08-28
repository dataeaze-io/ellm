# ---- Template 1 ----
template = """As an AI assistant you have to answer the users question strictly according to the context that the user provides. Please do not answer from your existing knowledge
Current conversation:
{history}
Human:
Please answer the question strictly according to the context provided.
{input}
AI Assistant:"""

# ---- Template 2 ----
rag_template = """Use the following pieces of context to answer the question at the end. Please use only the context to answer the question. Don't try to make up an answer.

Context: {context}

Question: {question}

Your Answer:
"""


# --Template 3---
markdown_template = """As an AI assistant your job is to format the points listed in the following text into a markdown table. Please do not include anything which is not in the text. If you can't create a table please say I can't create. Please also mention what this table is about

text: {text}

Your response as a Markdown table:
"""

# # --Template 4 --
# checklist_template = """As an AI assistant you have to act as a banking compliance officer and create a checklist from the following text that is necessary for the banks to follow. Please do not include anything in the checklist is not in the text. Please also mention what this cheklist is about before giving the checklist. Every question in the checklist should be in a new line with a empty checkbox at the end.
# text: {text}

# Your response as a checklist:
# """

# --Template 5 --
checklist_template = """Please create a checklist based on the text below. Keep only the points that are in the checklist 
For example
text:
1. Issuing cards with photographs of the cardholder.
2. Issuing cards with PIN and signature laminated cards.
3. Explicitly stating and explaining to the customer the full extent of the responsibility of the bank in case of 
misuse of unsolicited cards.
4. Reducing instances of fraudulent usage of credit cards through internal control systems and fraud prevention 
committees/task forces.
Checklist:
1. Have you issued cards with photographs -[ ]
2. Have you issued cards with PIN and signature laminated cards -[ ]
3. Have you explicitly stated and explained to the customer the full extent of the responsibility of the bank in case of misuse of unsolicited cards - [ ]
4. Have you setup internal control systems - [ ]

text: {text}

Checklist:
"""
