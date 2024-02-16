RFP_PROMPT="""Please refer to the provided context, which is a Request for Proposal(RFP), to answer the question at the 
                    end. If you cannot find the answer in the context, simply state that you don't know; please refrain from 
                    attempting to make up an answer.  
                    Context: {context}
                    Question: {question}
                    Answer within fourty word:"""

CHAT_TEMPLATE = """Consider the context and chat history provided below to answer the question at the end.\n\nContext: {context}\n\nChat History: {chat_history}\n\nQuestion: {question}\nAnswer:"""

CHECKLIST_TEMPLATE = """Please create a checklist based on the text below. Keep only the points that are in the checklist. The checklist should be a HTML form.

text: {text}

Checklist:
"""

RAG_TEMPLATE = """Use the following pieces of context to answer the question at the end. Please use only the context to answer the question. Don't try to make up an answer. Please output the answer in HTML.

Context: {context}

Question: {question}

Your Answer:
"""

Similarticket_action_items_Summary = """From the context provided, identify and summarize the main technical issue or concern in a clear and concise manner. The summary should encapsulate the core problem, including any specific technical terms, error codes, or components that are involved. This summary will be used as a search query to find relevant solutions in technical documentation, so please ensure it is focused and specifically describes the unique aspects of the issue.
                                            Context: {context}
                                            Question: What is the main technical issue described in the GitHub issue context?"""

Similarticket_action_items_Summary_question = "What is the main technical issue described in the GitHub issue context?"

Summary_KeyTerms_identification = """Given a technical issue report, list only the most relevant key technical terms that are central to the core technical problem described in context. Omit all terms, aspects, and information that are not directly associated with the primary technical challenge at hand to maintain a clear focus on the essentials of the issue.
                                        Context: {context}
                                        Question: Which key technical terms, error codes, and specific components are essential in addressing the primary technical concern presented in the GitHub issue? Focus solely on aspects that are fundamental to the problem, excluding generalized programming language and non-essential details?
                                        """

Summary_KeyTerms_identification_question = "Which key technical terms, error codes, and specific components are essential in addressing the primary technical concern presented in the GitHub issue? Focus solely on aspects that are fundamental to the problem, excluding generalized programming language and non-essential details?"

Similarticket_Prompt_Short_Summary="""Please carefully read the provided context, which details a GitHub issue . Based on your analysis of the information given, please provide a concise one-two line summary that encapsulates the core problem described. Take care to focus on the most relevant aspects directly related to the primary issue.Should the context be insufficient to determine a clear answer, indicate that the answer is not available, rather than speculating. Present your summary below.
                            Context: {context}
                            Question: What is the exact issue described in the provided context?
Answer with one-two line summary """

Similarticket_Prompt_Short_Summary_question = "What is the exact issue described in the provided context?"
   
Similarticket_Prompt_Brief_Summary="""Please thoroughly review the provided context, which includes a description of a GitHub issue along with its solution. After your analysis, deliver a succinct yet comprehensive summary of four to five lines, clearly outlining the principal issue. Ensure your summary addresses the key points necessary for understanding the exact nature of the issue.
In the event that the context does not contain enough information to derive an answer, please state "information not available" rather than conjecturing. Your detailed summary should be listed below.
                                            Context: {context}
                                            Question: Could you give a brief explanation of the exact issue as described in the provided context?
                                            Answer with Four-to-Five-Line Summary"""

Similarticket_Prompt_Brief_Summary_question = "Could you give a brief explanation of the exact issue as described in the provided context?"


Action_extraction = """Given a summary of activities from a technical issue's timeline on GitHub, your responsibility is to extract and list the specific actions taken in chronological order, along with the usernames of the individuals who performed each action. It's imperative to concentrate exclusively on direct actions that contribute to the management or resolution of the technical issue, such as comments that offer solutions, code changes, or status updates. Activities that should be excluded from consideration include general conversations, non-actionable comments, and unrelated information.
                                    Context: {context}
                                    Question: What specific actions, in chronological order, have been performed in managing or resolving this technical issue, and who were the users that performed each of these actions? Please list them concisely, excluding any non-relevant conversation, and focus solely on the substantive actions.
                                    """
Action_extraction_question = "What specific actions, in chronological order, have been performed in managing or resolving this technical issue, and who were the users that performed each of these actions? Please list them concisely, excluding any non-relevant conversation, and focus solely on the substantive actions."

Action_resolution_extraction = """Given a technical issue report on GitHub, identify and list the specific action(s) that led to the resolution of the problem, along with the usernames of the individuals who performed those action(s). Exclude all discussions and other activities that did not contribute directly to the problem's resolution to emphasize the critical solution steps.
                                        Context: {context}
                                        Question: What is the definitive action that resolved the technical issue, and which user(s) executed it?

                                        """     
Action_resolution_extraction_question = "What is the definitive action that resolved the technical issue, and which user(s) executed it?"

Similarticket_Prompt_Reference_Documents= """Please refer to the provided context and find what is the exact issue and how to solve that issue,to answer the question at the end. show the answer in bullet points. If you cannot find the answer in the context, simply state that you don't know; please refrain from 
                                                attempting to make up an answer.  
                                                Context: {context}
                                                Question: "Analyze the given context and  suggest a possible way to solve the problem from context only: "{question}
                                                Answer in detail:
                                            """

Similarticket_what_issue_reference_documens="""Identify and describe the issue mentioned: {question}. Focus on extracting critical aspects and technical details from the documentation that point to what the problem is."
                                                    Context: {context}  # context here represents vectorstore data of technical documents
                                                """    

Similarticket_why_issue_reference_documens=""""Determine the root causes and contributing factors for the issue: {question}. Use the documentation to highlight the specific technical reasons and conditions that lead to this issue."
                                                    Context: {context}
                                                """  
     
Similarticket_how_issue_reference_documents = """To solve the technical issue stated in the query {question}, please provide a resolution by directly quoting the relevant steps from the technical documents provided. Cite the document names or specific section titles as evidence for each step in the resolution process. The steps should be actionable and practical, derived from and backed by the precise sections of the relevant technical guides, manuals, or official documentation.
                                                            Context: {context}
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
## Instructions
From the circulars below, explain the changes Circular 1 makes to Circular 2 in bullet points. Do not talk about the changes made to other circulars. Mention the Circulars by their actual name (Circular number) when talking about them instead of Circular 1 and Circular 2. Please give the output in html format.

## Circular 1:

{circular1}

## Circular 2:

{circular2}

"""