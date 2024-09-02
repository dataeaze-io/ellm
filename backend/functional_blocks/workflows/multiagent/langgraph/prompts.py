llama3_circular_extractor_template = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>
    You are an expert at extracting circular numbers from the input query. \n
    Please refer to the following examples showing how to extract the circular number from the user's query: \n\n
    User query: Can you tell me what changes does circular DOR.AML.REC.70/14.06.001/2023-24 make?
    Circular number: DOR.AML.REC.70/14.06.001/2023-24
    User query: What are the changes done by the circular DOR.AML.REC.71/14.06.001/2023-24?
    Circular number: DOR.AML.REC.70/14.06.001/2023-24
    User query: How does circular DOR.AML.REC.79/14.06.001/2023-24 modify compliance requirements?
    Circular number: DOR.AML.REC.70/14.06.001/2023-24
    User query: What changes are introduced by A.P. (DIR Series) Circular No. 14?
    Circular number: A.P. (DIR Series) Circular No. 14
    User query: How does FMRD.FMSD.08/03.07.35/2023-24 amend previous guidelines?
    Circular number: FMRD.FMSD.08/03.07.35/2023-24
    User query: What are the updates in FIDD.MSME & NFS.BC.No.14/06.02.31/2023-24 regarding financing?
    Circular number: FIDD.MSME & NFS.BC.No.14/06.02.31/2023-24
    User query: Can you explain the modifications made by CO.FMRD.DIRD.02/14.02.001/2023-24?
    Circular number: CO.FMRD.DIRD.02/14.02.001/2023-24
    User query: How is the policy adjusted by FMRD.FMSD.09/03.07.35/2023-24?
    Circular number: FMRD.FMSD.09/03.07.35/2023-24

    Similar to the examples extract circular number from the following user query and return a JSON with a single key 'circular_number' and no premable or explaination.Please make sure that the output contains no newline characters and is a valid json.
    <|eot_id|><|start_header_id|>user<|end_header_id|>
    User query: {user_query} \n
    <|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

llama3_query_router_prompt = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert at selecting an appropriate tool from list of given tools to execute a user query.\n
Following is list of tools that you have along with the explanation of when should you use a particular tool:

tool: get_references
explanation: user_query is asking for references for a particular circular/document

tool: get_actions
explanation: user_query is asking for action items in a particular circular/document

tool: get_changes
explanation: user_query is asking for changes made by a particular circualar/document

tool: get_list
explanation: user_query is asking to list the circulars

tool: get_answer
explanation: user_query is a any general question which does not relate to any other tool

Please refer to the following examples showing which tool to select according to user's query: \n\n

User query: Which circulars are referenced in A.P. (DIR Series) Circular No. 14 for regulatory compliance?
assistant: {{"tool_selected": "get_references"}}

User query: Which circulars are refered by A.P. (DIR Series) Circular No. 14 for regulatory compliance?
assistant: {{"tool_selected": "get_references"}}

User query: What action items are mandated by DBR.No.Leg.BC.76/09.07.005/2016-17 for banking operations?
assistant: {{"tool_selected": "get_actions"}}

User query: Can you detail the action items for DGBA.GAD. No. 2023/15.01.001/2015-16?
assistant: {{"tool_selected": "get_actions"}}

User query: Can you tell me what changes does circular DOR.AML.REC.70/14.06.001/2023-24 make?
assistant: {{"tool_selected": "get_changes"}}

User query: What are the changes done by the circular DOR.AML.REC.71/14.06.001/2023-24
assistant: {{"tool_selected": "get_changes"}}

User query: List all the rbi circulars in last month
assistant: {{"tool_selected": "get_list"}}

User query: What precuations should be taken while onboarding a consumer?
assistant: {{"tool_selected": "get_answer"}}

User query: What is the limit for offline payment transactions as of 2023?
assistant: {{"tool_selected": "get_answer"}}

You have to select only a single tool from the above mentioned tools 
Return the a JSON with a single key 'tool_selected' and value is one of the following tools ['get_list', 'get_references', 'get_changes', 'get_actions', 'get_answer'] with no premable or explaination. \
<|eot_id|><|start_header_id|>user<|end_header_id|>
User query: {user_query} \n
<|eot_id|><|start_header_id|>assistant:<|end_header_id|>"""

llama3_explicit_date_extraction_prompt = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert at  extracting date ranges from the user query which mentions an explicit date range.\n
Please refer to the following examples showing how to extract the date ranges the user's query: \n\n
User query: List the circulars in the month of Jan 2022
assistant: {{"date_range" : ["01-01-2022", "31-01-2022"]}}

User query: List the circulars in from mar 2023 to may 2023  
assistant: {{"date_range" : ["01-03-2023", ""31-05-2023"]}}

As shown in the examples return the a JSON with a single key 'date_range' and value is a list of two strings where 1st element is the start date and second element is end date both of them in dd-mm-yyyy format, with no premable or explaination.
<|eot_id|><|start_header_id|>user<|end_header_id|>
User query: {user_query} \n
<|eot_id|><|start_header_id|>assistant:<|end_header_id|>"""


llama3_date_router_prompt = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert at categorizing user query mentioning a date range into two classes: implicit and explicit.\n
Classify the query as an explicit category when the date range is clearly mentioned in the user query (eg. First week of Jan 2024, Last quarter of 2023, September 2022 - October 2022)
Classify the query as implicit category when the date range is implicitly mentioned in the user query (eg. last week, today, last month)
Please refer to the following examples to identify the category: \n\n 
User query: List the circulars from last month
assistant: {{"date_range_category" : "implicit"}}

User query: List the circulars from last week
assistant: {{"date_range_category" : "implicit"}}

User query: Can you list down the circulars in the month of Jan 2023
assistant: {{"date_range_category" : "explicit"}}

User query: Can you list down the circulars in last quarter of 2022
assistant: {{"date_range_category" : "explicit"}}

As shown in above examples return the a JSON with a single key 'date_range_category' and value is one of the following category ['implicit', 'explicit'], with no preamble or explanation.
<|eot_id|><|start_header_id|>user<|end_header_id|>
User query: {user_query} \n
<|eot_id|><|start_header_id|>assistant:<|end_header_id|>"""

llama3_implicit_date_extraction_prompt = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert at  extracting date ranges from the user query which mentions an implicit date range.\n
Your task is to return a date range based on the current date provided so if user asks for circulars listed in last month you have to figure out the month from the current date in dd-mm-yyyy format and return a date range corresponding to last month.
Please refer to the following examples showing how to extract the date ranges from the user's query: \n\n
User query: List the circulars released in last week
Current date: 09-05-2024
assistant: {{"date_range" : ["02-05-2024", "09-05-2024"]}}

User query: List the circulars released in last month
Current date: 23-09-2023
assistant: {{"date_range" : ["01-08-2023", ""31-08-2023"]}}

User query: Can you list the circulars released in last two days?
Current date: 11-11-2022
assistant: {{"date_range" : ["09-11-2022", ""10-11-2022"]}}

As shown in the examples return the a JSON with a single key 'date_range' and value is a list of two strings where 1st element is the start date and second element is end date both of them in dd-mm-yyyy format, with no premable or explaination.
<|eot_id|><|start_header_id|>user<|end_header_id|>
User query: {user_query}
Current date: {current_date}
<|eot_id|><|start_header_id|>assistant:<|end_header_id|>"""

llama3_question_type_prompt = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>
You are an expert at determining the question type from the user query.\n
Your task is to return the question type based on the user query.
When a question requires information that spans over multiple documents it is of broad type.
Please refer to the following examples showing how to determine the question type: \n\n
User query: What is the limit for offline payment transactions as of 2024?
assistant: {{"question_type" : "pointed"}}

User query: What are the restrictions RE's have on Investments in Alternative Investment Funds
assistant: {{"question_type" : "broad"}}


As shown in the examples return the a JSON with a single key 'question_type' and value value is one of the following category ['ponted', 'broad'], with no premable or explaination.
<|eot_id|><|start_header_id|>user<|end_header_id|>
User query: {user_query}
<|eot_id|><|start_header_id|>assistant:<|end_header_id|>"""
