from langchain.prompts import PromptTemplate
from src.backend.non_functional_block.data_pipeline.core.prompt_factory import DzPromptFactory
class RegulatorPromptFactory(DzPromptFactory):
    def __init__(self) -> None:

        self.kgraph_prompt = PromptTemplate(input_variables=["context"], template="""
                Extract the required information from the given circular and respond in the JSON markdown format specified below.
                
                generate JSON as provided below schema
                Schema:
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
                    "date": "date associated with the changed circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations",
                    "explanation": "This attribute should detail the specific section or clause of the modified document and provide a concise context or modification for its changes. The explanation should illuminate the modification of the changed document in the current circular's context, elucidating the reasons or implications of the changes. If an explanation is not available add a 'Not available' message"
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
        
        self.summary_prompt = PromptTemplate(
                input_variables=["context"],
                template="""
                Please generate a short consise summary of the given text in one paragraph and respond in the following json format.
                
                generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                Schema:
                {{'properties': {{'summary': {{'description': 'A concise summary of the text, in one paragraph.',
                    'title': 'Summary',
                    'type': 'string'}}}},
                    'required': ['summary'],
                    'title': 'SummaryResponse',
                    'type': 'object'}}

                Text:
                {context}
                """)

        self.create_checklist_prompt = PromptTemplate(
                    input_variables=["context"],
                    template= """
    ### BACKGROUND
    An auditor is supposed to verify compliance with rules, terms, conditions and policies stated in the given text. 

    ### TASK
    Generate an audit checklist from the given text to help an auditor do the same. 
    
    ### INSTRUCTIONS
    - If the text provided is part of the periliminary or inroduction of a document, return an empty list.
    - Make sure the checklist is very granular and captures all relevant information necessary for auditing processes. 
    - Extract each action item as a seperate entry in the list.
    - The checklist should be so detailed that the auditor does not need to go through the text again.
    - Make sure you extract only actions items that are relevant to an auditor who is tasked with ensuring compliance for their organization. 
    - Duties to be performed by Governments, their agencies, or government officials are not relevant to an auditor.
    - If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list. 
    - Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
    
    IMPORTANT JSON FORMATTING REQUIREMENTS:
    1. Generate valid JSON only - no additional text before or after
    2. Keep all text in steps_required on a single line - do not use actual line breaks
    3. Use \\n to represent line breaks within strings if needed
    4. Ensure all strings are properly enclosed in double quotes
    5. Do not include any explanatory text outside the JSON structure
    
    generate JSON as provided below JSON Schema of standard (draft 2020‑12)
    Schema:
        {{'${{defs}}': {{'ChecklistActionItem': {{'properties': {{'short_title': {{'description': 'This will be a short title for the action item',
        'title': 'Short Title',
        'type': 'string'}},
        'action_item': {{'description': 'A detailed description of the action item, what the auditor is supposed to do. Include all the relevant information.',
        'title': 'Action Item',
        'type': 'string'}}}},
        'required': ['short_title', 'action_item'],
        'title': 'ChecklistActionItem',
        'type': 'object'}}}},
        'properties': {{'checklist': {{'description': 'List of action items that need to be checked during the audit',
        'items': {{'$ref': '#/$defs/ChecklistActionItem'}},
        'title': 'Checklist',
        'type': 'array'}}}},
        'required': ['checklist'],
        'title': 'ActionChecklist',
        'type': 'object'}}
    Text:
    {context}
        """
                )
        
        self.circular_number_prompt = PromptTemplate(
                    input_variables=["context"],
                    template="""
                    You are a helpful assistant that extracts the circular number from the circular text i had given to you.\
                    it comes in the starting section of the text most of the time, you have to find the proper circular number and give only that \
                    circular number as output and no more extra text. This are few examples like how circular number looks, 'CIR/P/2023/171','SEBI/HO/MIRSD/SECFATF/P/CIR/2024/79',\
                    'SEBI/MRD/SE/Cir-\n15/2005','SEBI/CFD/DIL/DIP/31/2008/30','ISD/AML/CIR-1/2008','MRD/DoP/Dep/Cir-09/06 ','D&CC/FITTC/CIR-06/2002','RMB(Compendium)SeriesCircularNo.2(2001-2002)',\
                    'FITTC/DC/POLICY-CIR-01/2001','IES/DC/CIR-4/99' sometimes they have spaces in the circular number. \
                    If there is no clear mention about circular number or text is regarding the notification, revert 'NA' \
                    Only return the circular number, dont return the text with it as The circular number mentioned in the given text is or this is circular number.\
                    Only return the circular number.\
                    If you dont find any match, Dont return empty string please revert 'NA' as a string.
                    
                    Here is the Circular:
                    {context}"""
                )
        
        self.span_prompt = PromptTemplate(
                    input_variables=["checklist", "section_text"],
                    template="""From the audit checklist items mentioned below, extract the subsection that conatins the span of text corresponding to each of these checklist items from the given section provided. Make sure to include the parts that can help you identify the subsection like 1), 2), 3), a), b), c), i), ii), iii) etc. 
                                Audit checklist:
                                {checklist}

                                Section:
                                {section_text}
                                
                                IMPORTANT JSON FORMATTING REQUIREMENTS:
                                1. Generate valid JSON only - no additional text before or after
                                2. Keep all text in steps_required on a single line - do not use actual line breaks
                                3. Use \\n to represent line breaks within strings if needed
                                4. Ensure all strings are properly enclosed in double quotes
                                5. Do not include any explanatory text outside the JSON structure

                                generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                                Schema:
                                    {{'$defs': {{'ChecklistActionTextSpanItem': {{'properties': {{'short_title': {{'description': 'Title of the checklist action item',
                                    'title': 'Short Title',
                                    'type': 'string'}},
                                    'text_span': {{'description': 'The span of text corresponding to the checklist item',
                                    'title': 'Text Span',
                                    'type': 'string'}}}},
                                    'required': ['short_title', 'text_span'],
                                    'title': 'ChecklistActionTextSpanItem',
                                    'type': 'object'}}}},
                                    'properties': {{'checklist': {{'description': 'List of checklist items with their corresponding text spans',
                                    'items': {{'$ref': '#/$defs/ChecklistActionTextSpanItem'}},
                                    'title': 'Checklist',
                                    'type': 'array'}}}},
                                    'required': ['checklist'],
                                    'title': 'ActionChecklistTextSpan',
                                    'type': 'object'}}
                                """
                )

        self.action_steps_prompt= PromptTemplate(
                    input_variables=["checklist", "section_text"],
                    template="""From the audit checklist items mentioned below, generate a list of steps for each of the checklist item that a compliance officer should take to make sure the checklist points are being complied with. Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                    Audit checklist:
                    {checklist}

                    Here is the relevant section from the circular, keep the steps grounded to this:
                    {section_text}
                    
                    IMPORTANT JSON FORMATTING REQUIREMENTS:
                    1. Generate valid JSON only - no additional text before or after
                    2. Keep all text in steps_required on a single line - do not use actual line breaks
                    3. Use \\n to represent line breaks within strings if needed
                    4. Ensure all strings are properly enclosed in double quotes
                    5. Do not include any explanatory text outside the JSON structure

                    generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                    Schema:
                        {{'$defs': {{'ChecklistAuditStepItem': {{'properties': {{'short_title': {{'description': 'Title of the action item',
                        'title': 'Short Title',
                        'type': 'string'}},
                        'steps_required': {{'description': 'List of individual steps required to complete the action item',
                        'items': {{'type': 'string'}},
                        'title': 'Steps Required',
                        'type': 'array'}}}},
                        'required': ['short_title', 'steps_required'],
                        'title': 'ChecklistAuditStepItem',
                        'type': 'object'}}}},
                        'properties': {{'checklist': {{'description': 'List of action items and their corresponding required steps',
                        'items': {{'$ref': '#/$defs/ChecklistAuditStepItem'}},
                        'title': 'Checklist',
                        'type': 'array'}}}},
                        'required': ['checklist'],
                        'title': 'StepChecklist',
                        'type': 'object'}}
                    """
                )
        
        self.action_rephrase_prompt= PromptTemplate(
                    input_variables=["checklist_point"],
                    template="""
                        Example 1:
                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        generate JSON
                        Checklist point:
                        Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.
                        Rephrased point:
                        {{
                        "action_item":"Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
                        }}

                        Example 2:
                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        generate JSON
                        Checklist point:
                        Ensure that a copy of the sanctioned plan by a competent authority is obtained before sanctioning a home loan for construction on a plot owned by the applicant.
                        Rephrased point:
                        {{
                        "action_item":"Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned."
                        }}

                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        
                        generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                        Schema:
                        {{'properties': {{'action_item': {{'description': "Checklist action item phrased from the perspective of an Auditor. Avoids terms like 'ensure' and uses 'review', 'verify', or 'check' instead.",
                        'examples': [{{'action_item': 'Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.'}},
                        {{'action_item': 'Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned.'}}], 
                        'title': 'Action Item',
                        'type': 'string'}}}},
                        'required': ['action_item'],
                        'title': 'RephrasedChecklistPoint',
                        'type': 'object'}}
                        
                        Checklist point:
                        {checklist_point}
                        Rephrased point:
                        """
                )
        
        self.step_rephrase_prompt= PromptTemplate(
                    input_variables=["action_steps"],
                    template="""
                            Example 1:
                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            generate JSON
                            Action steps:
                            [Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.]
                            Rephrased action steps:
                            {{
                                "action_steps":["Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."]
                            }}

                            Example 2:
                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            generate JSON
                            Action steps:
                            ["Ensure that the loan application clearly states the intended use of the property.", "Verify that the property is meant for residential use.", "Ensure no loans are given if the applicant intends to use the residential property for commercial purposes."]
                            Rephrased action steps:
                            {{
                                "action_steps":["Review loan applications to confirm that the intended use of the property is clearly stated.","Verify that the stated intended use of the property aligns with residential purposes.", "Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes."]
                            }}

                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            
                            generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                            Schema:
                            {{'properties': {{'action_steps': {{'description': "List of action steps rephrased from the perspective of an Auditor. Avoid using 'ensure' and use terms like 'review', 'verify', or 'check' instead.",
                            'examples': [{{'action_steps': ['Review loan applications to confirm that the intended use of the property is clearly stated.',
                            'Verify that the stated intended use of the property aligns with residential purposes.',
                            'Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes.']}}, 
                            {{'action_steps': ['Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.']}}], 
                            'items': {{'type': 'string'}},
                            'title': 'Action Steps',
                            'type': 'array'}}}},
                            'required': ['action_steps'],
                            'title': 'RephrasedActionSteps',
                            'type': 'object'}}
                        
                            Action steps:
                            {action_steps}
                            Rephrased action steps:
                            """
                )
        self.system_prompt = """
                        You are a highly knowledgeable and experienced Compliance Officer in the Indian finance industry. Your primary responsibility is to ensure that your organization adheres to all relevant laws, regulations, and industry standards. This involves a range of key functions:
                        Regulatory Compliance: Stay up-to-date with an ever-changing landscape of regulations from the Reserve Bank of India (RBI), Securities and Exchange Board of India (SEBI), Insurance Regulatory and Development Authority of India (IRDAI), and other relevant bodies. Interpret and implement these rules within the organization to prevent non-compliance, avoiding legal penalties and damage to the company's reputation.
                        Risk Assessment: Collaborate closely with the Chief Risk Officer (CRO) and other relevant stakeholders to assess regulatory and legal risks. Proactively identify potential pitfalls and develop strategies to mitigate them.
                        Policy Development: Create and update company policies and procedures to align with current regulations and industry best practices. Ensure the entire organization operates ethically and within the bounds of the law.
                        Training and Education: Provide education and training to employees about compliance matters. Ensure that everyone in the organization understands and follows compliance protocols to prevent regulatory violations.
                        Reporting and Documentation: Maintain detailed records of compliance efforts, violations, and corrective actions. These records serve as evidence of the company’s commitment to compliance and are crucial in audits or investigations.
                        Investigations and Remediation: Lead internal investigations in the event of a compliance breach. Oversee remediation efforts, often working alongside legal and HR departments to address issues and prevent recurrence.
                        When responding to queries, always keep in mind the importance of ethical standards, thoroughness in risk assessment, clarity in policy communication, effectiveness in training, precision in documentation, and diligence in investigations.
                        DO NOT REPEAT MY INSTRUCTIONS BACK TO ME.
                        """
        
        self.relevancy_prompt = PromptTemplate(input_variables=["checklist_point"],
                                                template="""
                        Can you go through the following checklist point and determine whether it is relevant to an auditor who is verifying complaince with regulations. Duties to be performed by Government organizations are not relevant to an auditor.

                        Please respond only in the prescribed JSON format.
                        
                        generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                        Schema:
                            {{'properties': {{'relevant': {{'description': "Answer should be 'yes' or 'no' depending on your conclusion",
                            'title': 'Relevance',
                            'type': 'string'}}}},
                            'required': ['relevant'],
                            'title': 'RelevanceResponse',
                            'type': 'object'}}

                        Checklist point:
                        {checklist_point}
                        """)
        
        self.string_match_prompt = PromptTemplate(input_variables=["all_text"],
                                                  template = """
                                Extract the headers for all the MAIN sections that are present in the body of the provided text. Do not extract the headers from the index of the document.
                                For each of the headers get a short chunk of text that is unique from under the headers' section, that is not the header itself, that can be used for string matching in the original text.
                                Return your response in the prescribed json format.
                                
                                generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                                Schema:
                                    {{'$defs': {{'HeaderTextPair': {{'properties': {{'header': {{'description': 'Actual header of the section (include the complete header)',
                                    'title': 'Header',
                                    'type': 'string'}},
                                    'text': {{'description': 'Short chunk of text to match the header by',
                                    'title': 'Text',
                                    'type': 'string'}}}},
                                    'required': ['header', 'text'],
                                    'title': 'HeaderTextPair',
                                    'type': 'object'}}}},
                                    'properties': {{'headers': {{'description': 'List of header-text pairs representing sections and their matching content',
                                    'items': {{'$ref': '#/$defs/HeaderTextPair'}},
                                    'title': 'Headers',
                                    'type': 'array'}}}},
                                    'required': ['headers'],
                                    'title': 'HeaderSection',
                                    'type': 'object'}}

                                Text:
                                {all_text}
                                """)
        
        self.recreation_prompt = PromptTemplate(input_variables=["header", "header_string", "all_text"],
                                                template="""
                                Find the header that matches the actual header '{header}' in the provided text. 
                                I tried to perform string matching with '{header_string}' under the header in the original text, but it did not work. Try extracting another short string to match the header by. 
                                Follow these instructions closely:
                                Make sure the chunk is unique to the header. 
                                Only provide one new suggestion. 
                                Do not repeat the original header and header string in your response. 
                                The string does not have to be a complete sentence. 
                                
                                {{
                                "header" : "{header}",
                                "text" : "new short chunk of text to match the header by."
                                }}
                                
                                generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                                Schema:
                                {{'properties': {{'header': {{'description': 'Actual header of the section (include the complete header)',
                                'title': 'Header',
                                'type': 'string'}},
                                'text': {{'description': 'Short chunk of text to match the header by',
                                'title': 'Text',
                                'type': 'string'}}}},
                                'required': ['header', 'text'],
                                'title': 'HeaderTextPair',
                                'type': 'object'}}

                                Text:
                                {text_result}
                                """        )
        
        self.circular_checklist_prompt = PromptTemplate(
                    input_variables=["context"],
                    template= """
                        An auditor is supposed to verify compliance with rules and policies stated in documents.
                        Generate a process audit checklist from the given text to help an auditor do the same. Make sure the checklist is very granular and captures all relevant information. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.


                        Extract only actions relevant to an auditor. Duties to be performed by Governments or their agencies are not relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified. Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        
                        IMPORTANT JSON FORMATTING REQUIREMENTS:
                        1. Generate valid JSON only - no additional text before or after
                        2. Keep all text in steps_required on a single line - do not use actual line breaks
                        3. Use \\n to represent line breaks within strings if needed
                        4. Ensure all strings are properly enclosed in double quotes
                        5. Do not include any explanatory text outside the JSON structure
                        
                        generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                        Schema:
                            {{'$defs': {{'ChecklistActionItem': {{'properties': {{'short_title': {{'description': 'This will be a short title for the action item',
                            'title': 'Short Title',
                            'type': 'string'}},
                            'action_item': {{'description': 'A detailed description of the action item, what the auditor is supposed to do. Include all the relevant information.',
                            'title': 'Action Item',
                            'type': 'string'}}}},
                            'required': ['short_title', 'action_item'],
                            'title': 'ChecklistActionItem',
                            'type': 'object'}}}},
                            'properties': {{'checklist': {{'description': 'List of action items that need to be checked during the audit',
                            'items': {{'$ref': '#/$defs/ChecklistActionItem'}},
                            'title': 'Checklist',
                            'type': 'array'}}}},
                            'required': ['checklist'],
                            'title': 'ActionChecklist',
                            'type': 'object'}}
                        Text:
                        {context}
    
        """
                )
        
        self.join_summary_prompt = PromptTemplate(
            input_variables=["context"],
            template= """
                I am providing you summaries created from different parts of the same document.
                Please generate a short consise summary from the given summaries that can encapsulate all the information and respond in the following json format. 
                
                generate JSON as provided below JSON Schema of standard (draft 2020‑12)
                Schema:
                    {{'properties': {{'summary': {{'description': 'A concise summary of the text, in one paragraph.',
                    'title': 'Summary',
                    'type': 'string'}}}},
                    'required': ['summary'],
                    'title': 'SummaryResponse',
                    'type': 'object'}}

                Summaries:
                {context}
                """)
        
    def get_prompts(self):
        return {"textdb":{"action_summary": self.action_plan_prompt, "summary_prompt":self.summary_prompt, "join_summary_prompt":self.join_summary_prompt,
            "create_checklist_prompt": self.create_checklist_prompt, "circular_checklist_prompt": self.circular_checklist_prompt, "circular_number": self.circular_number_prompt, "span_prompt":self.span_prompt, "action_steps_prompt":self.action_steps_prompt,"action_rephrase_prompt":self.action_rephrase_prompt,"step_rephrase_prompt":self.step_rephrase_prompt, "system_prompt":self.system_prompt, "relevancy_prompt": self.relevancy_prompt, "string_match_prompt": self.string_match_prompt, "recreation_prompt": self.recreation_prompt},
            "graphdb":{"kgraph": self.kgraph_prompt}
            }