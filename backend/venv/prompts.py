# ---- Template 1 ----
template = """As an AI assistant you have to answer the users question strictly according to the context that the user provides. Please do not answer from your existing knowledge
Current conversation:
{history}
Human:
Please answer the question strictly according to the context provided.
{input}
AI Assistant:"""

# ---- Template 2 ----
rag_template = """Use the following pieces of context to answer the question at the end. Please use only the context to answer the question. Don't try to make up an answer. Please output the answer in HTML.

Context: {context}

Question: {question}

Your Answer:
"""


# --Template 3---
markdown_template = """As an AI assistant your job is to format the points listed in the following text into a markdown table. Please do not include anything which is not in the text. Please also mention what this table is about before printing the table.

text: {text}

Markdown table:
"""

# # --Template 4 --
# checklist_template = """As an AI assistant you have to act as a banking compliance officer and create a checklist from the following text that is necessary for the banks to follow. Please do not include anything in the checklist is not in the text. Please also mention what this cheklist is about before giving the checklist. Every question in the checklist should be in a new line with a empty checkbox at the end.
# text: {text}

# Your response as a checklist:
# """

# --Template 5 --
# checklist_template = """Please create a checklist based on the text below. Keep only the points that are in the checklist. 
# For example
# text:
# 1. Issuing cards with photographs of the cardholder.
# 2. Issuing cards with PIN and signature laminated cards.
# 3. Explicitly stating and explaining to the customer the full extent of the responsibility of the bank in case of 
# misuse of unsolicited cards.
# 4. Reducing instances of fraudulent usage of credit cards through internal control systems and fraud prevention 
# committees/task forces.
# Checklist:
# 1. Have you issued cards with photographs -[ ]
# 2. Have you issued cards with PIN and signature laminated cards -[ ]
# 3. Have you explicitly stated and explained to the customer the full extent of the responsibility of the bank in case of misuse of unsolicited cards - [ ]
# 4. Have you setup internal control systems - [ ]

# text: {text}

# Checklist:
# """
checklist_template = """Please create a checklist based on the text below. Keep only the points that are in the checklist. The checklist should be a HTML form.

text: {text}

Checklist:
"""
# References
reference_template = """Read the following notifcation/circular and remember it and then answer the question below.
## Context 
{text} 
## Question
The current circular DOES NOT count as a reference document. Keeping that in mind, what are the circulars, regulations or Acts that are mentioned or referenced to in this circular?
"""

# Changes
changes_template = """Read the following notifcation/circular and remember it and then use it to answer question below 
## Context 
{text} 
{references} 
## Question 
What changes does this circular make to the circulars, regulations or Acts that are referrenced here. Make sure to mention the circular, regulaion or Act. If there are no changes to note, mention that."""

# Relevance prompt
relevance_template = """
   The following text is a notification from SEBI(Securities and Exchange Board of India). Could you read it and tell me who it is addressed to in bullet points?
   Here is the notification: {text}  
"""

# Action plan prompt
action_plan_template = """
The following text is a notification from SEBI(Securities and Exchange Board of India). Could you read it and answer the following questions?
1. ActionRequired: Actions required as per the notification
2. ImportantDates:
   - PreviousDeadline: Previous deadline (if applicable).
   - NewDeadline: New deadline (if applicable)
Here is the notification: 
{text} """

compliance_message = """
Welcome to compliance mode. These are some commands and guidelines you can use to control how I should assist you. <br>
These are the 10 latest circulars from SEBI. Choose one from the list or you can search for a particular document with the following options:<br>
<ul>
<li>/search_number --> Search with the circular number.</li>
<li>/search_title --> Search with the keyword from the title. </li>
<li>/search_date --> Search with date of the circular. </li>
</ul>

After selecting a circular, you can perform any of the following actions: <br>
<ul>
<li>/relevance --> Who are the recipients of this circular? For whom is the circular relevant? </li>
<li>/action --> What are the action items mentioned in the circular? What should be the action mitigation plan? </li>
<li>/reference --> What all Circulars/Acts/Regulations are reffered in this circular? </li>
<li>/changes --> What are the new changes mentioned in this circular? </li>
</ul>
"""

help_message = """Hi, I am BankerEaze &#129302;. These are some commands that you can use to control how I should respond to you.<br>
<br>

<h3> Switching the modes </h3>
Following are the commands you can use to switch the modes:
<ul>
<li> <button>/search</button>: Enter into search mode </li>
<li> <button>/chat</button>: Enter into chat mode</li>
</ul>

<h3> Helper commands </h3>
Following are the commands you can use as helpers:
<ul>
<li> <button>/checklist</button>: Create a checklist out of your latest response </li>
<li> <button>/new</button>: Start a new chat with search mode enabled by default </li>
</ul>

<h3> Topic commands </h3>
While you are in search mode you can refine your search if you know the topic you want to search for. This will give you better responses. <br>
Following are the topics which you can type to enter into a refined search mode.
<ul>
<li> <button>@Accounting Standards</button> </li>
<li> <button>@Credt card</button> </li>
<li> <button>@Asset Liability Management</button> </li>
<li> <button>@Derivatives</button> </li>
<li> <button>@Disclosures</button> </li>
<li> <button>@Financial statements</button> </li>
<li> <button>@Repo Transactions</button> </li>
</ul>

"""

explanation_prompt = """
Circular 1:

{circular1}

Circular 2:

{circular2}

Above are two circulars, go through both of them and explain the changes Circular 1 makes to Circular 2 in bullet points. Do not talk about the changes made to other circulars. Mention the Circulars by their actual name (Circular number) when talking about them instead of Circular 1 and Circular 2. Please give the output in html format.
"""