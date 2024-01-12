RFP_PROMPT="""Please refer to the provided context, which is a Request for Proposal(RFP), to answer the question at the 
                    end. If you cannot find the answer in the context, simply state that you don't know; please refrain from 
                    attempting to make up an answer.  
                    Context: {context}
                    Question: {question}
                    Answer within fourty word:"""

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

