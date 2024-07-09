from langchain.prompts import PromptTemplate

def get_kgraph_prompt():
    template = """
    Extract the required information from the given circular and respond in the JSON markdown format specified below.
    Wrap the JSON response in ```
    ##JSON FORMAT
    {{
    "referredDocuments":
    [
        {{
        "document_type": "Whether the referred document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
        "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
        "date": "date associated with the referenced circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations",
        "explanation": "This attribute should detail the specific section or clause of the referenced document and provide a concise context or rationale for its reference. The explanation should illuminate the relevance of the referred document in the current circular's context, elucidating the reasons or implications of the reference. If an explanation is not available add a 'Not available' message"
        }}
    ],
    "changedDocuments":
    [
        {{
        "document_type": "Whether the changed document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
        "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
        "date": "date associated with the changed circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations"
        }}
        ]
    }}

    referredDocuments relationship should be established when the current circular references another act, regulation, master direction, circular or master circular. Return an empty list for this relationship if there are no refered documents. 
    changedDocuments relationship is to be established exclusively when the current circular enacts modifications to any acts, regulations, or other circulars mentioned within it. Return an empty list for this relationship if there are no changed documents. 
    {context}
    """

    kgraph_prompt = PromptTemplate(input_variables=["context"], template=template)
    return kgraph_prompt

def get_action_prompt():
    action_plan_prompt = PromptTemplate(
    input_variables=["context"],
    template="""
    The following text is a notification from RBI. Could you read it and provide the following information in a JSON markdown? 
    Wrap the JSON response in ```
    1. `ActionRequired`: Actions required as per the notification.(if applicable)
    2. `PreviousDeadline`: The previous deadline in the format dd-mm-yyyy(if applicable).
    3. `NewDeadline`: The new deadline in the format dd-mm-yyyy (if applicable).
    4. 'Sender': The name of the person who sent the notification.
    5. 'Summary': A concise summary of the notification in one paragraph.

    Here is the notification:
    {context}""")
    return action_plan_prompt

def get_checklist_prompt():
    checklist_prompt = PromptTemplate(
        input_variables=["context"],
        template= """
        An audit checklist is a tool used during the conduct of an audit. Defined broadly, audit is an inspection or a systematic, independent and documented review of an organisation's financial activities or management systems.
        A process audit checklist is a list of questions that you can use to evaluate performance across departments to determine whether processes are functioning effectively.
        Generate a comprehensive process audit checklist from the given text. Ensure each action item is clear and concise, capturing critical details necessary for auditing processes. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.

        Extract only actions relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified.

        Return it in the following json format:
        {{
            "checklist":[
                {{
                    short_title: This will be a short title for the action item
                    action_item: A detailed description of the action item, what the auditor is supposed to do. Include all the relevant information.

                }}
            ]
        }}
        Text:
        {context}
        Wrap the JSON response in ```
        """
    )
    return checklist_prompt