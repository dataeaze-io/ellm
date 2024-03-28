from langchain.prompts import PromptTemplate

def get_kgraph_prompt():
    template = """
    Extract the required information from the given circular and respond in the JSON format specified below.

    ##JSON FORMAT
    {{
    "referredDocuments": "This relationship should be established when the current circular references another act, regulation, master direction, circular or master circular".
    [
        {{
        "document_type": "Whether the referred document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
        "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
        "date": "date associated with the referenced circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations",
        "explanation": "This attribute should detail the specific section or clause of the referenced document and provide a concise context or rationale for its reference. The explanation should illuminate the relevance of the referred document in the current circular's context, elucidating the reasons or implications of the reference. If an explanation is not available add a 'Not available' message"
        }}
    ],
    "changedDocuments":"This relationship is to be established exclusively when the current circular enacts modifications to any acts, regulations, or other circulars mentioned within it"
    [
        {{
        "document_type": "Whether the changed document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
        "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
        "date": "date associated with the changed circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations"
        }}
        ]
    }}

    {context}
    """

    kgraph_prompt = PromptTemplate(input_variables=["context"], template=template)
    return kgraph_prompt

def get_action_prompt():
    action_plan_prompt = PromptTemplate(
    input_variables=["context"],
    template="""
    The following text is a notification from RBI. Could you read it and provide the following information in a JSON format?
    1. `ActionRequired`: Actions required as per the notification.(if applicable)
    2. `PreviousDeadline`: The previous deadline in the format dd-mm-yyyy(if applicable).
    3. `NewDeadline`: The new deadline in the format dd-mm-yyyy (if applicable).
    4. 'Sender': The name of the person who sent the notification.
    5. 'summary': A concise summary of the notification in one paragraph.

    Here is the notification:
    {context}""")
    return action_plan_prompt
