from langchain.prompts import PromptTemplate
from backend.non_functional_block.data_pipeline.core.prompt_factory import DzPromptFactory
class RbiPromptFactory(DzPromptFactory):
    def __init__(self) -> None:

        self.kgraph_prompt = PromptTemplate(input_variables=["context"], template="""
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
                """)

        self.action_plan_prompt = PromptTemplate(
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

        self.create_checklist_prompt = PromptTemplate(
                    input_variables=["context"],
                    template= """
    An audit checklist is a tool used during the conduct of an audit. Defined broadly, audit is an inspection or a systematic, independent and documented review of an organisation's financial activities or management systems.
    A process audit checklist is a list of questions that you can use to evaluate performance across departments to determine whether processes are functioning effectively.
    Generate a comprehensive process audit checklist from the given text. Ensure each action item is clear and concise, capturing critical details necessary for auditing processes. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.

    Extract only actions relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified.
    Wrap the JSON response in triple backticks (```)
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
    
        """
                )
        
        self.circular_number_prompt = PromptTemplate(
                    input_variables=["context"],
                    template="""
                    You are a helpful assistant that extracts the circular number from the circular text i had given to you.\
                    it comes in the starting section of the text most of the time, you have to find the proper circular number and give only that \
                    circular number as output and no more extra text. This are few examples like how circular number looks, \
                    'FEMA 398/RB-2020', 'F. No.4 (2) W & M/2017(iii):', 'F.No.4(7)W&M / 2017(ii)'\
                    for 'RBI/2024-25/60 DoR.FIN.REC.No. 32/ 20.16.056/ 2024-25' do not give circular number as 'RBI/2024-25/60 ' give it as 'RBI/2024-25/60\nDoR.FIN.REC.No. 32/ 20.16.056/ 2024-25',\
                    for 'RBI/2024-25/25 FIDD.CO.FSD.BC.No.8/05.02.001/2024-25' do not give circular number as 'RBI/2024-25/25' give it as 'RBI/2024-25/25\nFIDD.CO.FSD.BC.No.8/05.02.001/2024-25',\
                    for 'RBI/2018-2019/138 DPSS.CO.OD.No.1916/06.07.011/2018-19' do not give circular number as 'RBI/2018-2019/138' give it as 'RBI/2018-2019/138\nDPSS.CO.OD.No.1916/06.07.011/2018-19',\
                    for 'RBI/2021-2022/51 DCM(Plg).No. 51961/10.27.00/2021-22' do not give circular number as 'RBI/2021-2022/51' give it as 'RBI/2021-2022/51\nDCM(Plg).No. 51961/10.27.00/2021-22',\
                    for 'RBI/2024-25/12 DOR.STR.REC.8/21.04.048/2024-25' do not give circular number as 'RBI/2024-25/12' give it as 'RBI/2024-25/12\nDOR.STR.REC.8/21.04.048/2024-25',\
                    for 'RBI/2024-2025/43 FED Circular No. 11' do not give circular number as 'RBI/2024-2025/43' give it as 'RBI/2024-2025/43\nFED Circular No. 11',\
                    for 'RBI/2024-25/47 A.P. (DIR Series) Circular No. 13' do not give circular number as 'RBI/2024-25/47' give it as 'RBI/2024-25/47\nA.P. (DIR Series) Circular No. 13',\
                    for 'RBI/2024-25/49 A.P. (DIR Series) Circular No. 15' do not give circular number as 'RBI/2024-25/49' give it as 'RBI/2024-25/49\nA.P. (DIR Series) Circular No. 15',\
                    for 'RBI/2017-18/142 DGBA.GBD.No.2324/42.01.029/2017-18' do not give circular number as 'RBI/2017-18/142' give it as 'RBI/2017-18/142\nDGBA.GBD.No.2324/42.01.029/2017-18',\
                    If there is no clear mention about circular number or text is regarding the notification, revert 'NA' \
                    Only return the circular number, dont return the text with it as The circular number mentioned in the given text is or this is circular number.\
                    Only return the circular number.\
                    If you dont find any match, Dont return empty string please revert 'NA' as a string.
                    
                    Here is the Circular:
                    {context}"""
                )
        
    def get_prompts(self):
        return {"textdb":{"action_summary": self.action_plan_prompt,
            "create_checklist_prompt": self.create_checklist_prompt, "circular_number": self.circular_number_prompt},
            "graphdb":{"kgraph": self.kgraph_prompt}
            }