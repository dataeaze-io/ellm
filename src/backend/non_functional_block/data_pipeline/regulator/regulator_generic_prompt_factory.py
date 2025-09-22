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
            input_variables=["context", "schema"],
            template= """
            You are assisting an internal auditor reviewing a regulatory/compliance document.

            Task: Create a **concise compliance summary** of the document.

            **Output requirements:**
            - Use **no more than 6 bullet points**.
            - Each bullet must highlight a material compliance obligation, control, reporting duty, timeline, or risk.
            - Combine or generalize overlapping points to avoid repetition.
            - Exclude low-level instructions unless they significantly affect compliance or audit risk.
            - Focus on what the auditor must check, validate, or monitor.

            **Formatting:**
            - Output must be a valid JSON object wrapped in triple backticks.
            - Do not include the schema definition itself.
            - Ensure the output matches the schema exactly.
            - If no relevant compliance content is found, return an empty schema-valid JSON.

            ### SCHEMA:
            {schema}

            ### Document Text:
            {context}
            """
        )


        self.create_checklist_prompt_regllm = PromptTemplate(
            input_variables=["context"],
            template= "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are an expert at creating an auditor's checklist from a given text of a regulatory compliance document<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n### TEXT:\n{context}<|eot_id|>"
            )
        
        self.json_correction_prompt_regllm = PromptTemplate(
            input_variables=["invalid_json"],
            template="<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are an expert at identifying and correcting JSON validation errors in regulatory document data. Your task is to fix JSON parsing errors including unescaped newline characters, missing quotes around annexure references, inconsistent formatting, corrupted text, and other JSON validation issues. Return only the corrected valid JSON data.<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n### TASK: Correct the following invalid JSON data\n\n### INVALID JSON:\n{invalid_json}\n\n### INSTRUCTIONS:\nPlease identify and fix all issues in the above JSON data including:\n- Text truncation/corruption\n- Missing spaces in text  \n- Missing quotes around references\n- Unescaped newline characters\n- Formatting and structural issues\n- Any other JSON validation problems\n\nReturn only the corrected JSON data.<|eot_id|>"
        )

        self.create_checklist_prompt_version1 = PromptTemplate(
                    input_variables=["context", "schema"],
                    template= """
    ### BACKGROUND
    An auditor is supposed to verify compliance with rules, terms, conditions and policies stated in the given text. 

    ### TASK
    - Generate an audit checklist from the given text to help an auditor do the same. 
    
    ### INSTRUCTIONS
    - If the text provided is part of the Preliminary or Introduction of a document, return a valid JSON object that conforms to the expected schema but contains no data.
    - Make sure the checklist is very granular and captures all relevant information necessary for auditing processes. 
    - Extract each action item as a seperate entry in the list.
    - The checklist should be so detailed that the auditor does not need to go through the text again.
    - Make sure you extract only actions items that are relevant to an auditor who is tasked with ensuring compliance for their organization. 
    - Duties to be performed by Governments, their agencies, or government officials are not relevant to an auditor.
    - If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list. 
    - Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
    
    ### OUTPUT FORMAT
    - The output Checklist should be in the JSON format
    
    ### JSON SCHEMA:
    {schema}
    
    ### IMPORTANT JSON FORMATTING INSTRUCTIONS
    1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
    2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
    3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
    

    ### TEXT:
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
        
        self.span_prompt_regllm = PromptTemplate(
                input_variables=["checklist", "section_text"],
                template="""<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\n<|eot_id|><|start_header_id|>user<|end_header_id|>\n\nFrom the audit checklist items mentioned below, extract the subsection that contains the span of text corresponding to each of these checklist items from the given section provided. Make sure to include the parts that can help you identify the subsection like 1), 2), 3), a), b), c), i), ii), iii) etc. \nAudit checklist:\n{checklist}\n\nSection:\n{section_text}\n\nRespond in the following JSON format, wrap the json response in ```json:\n{{\n"checklist": [\n        {{\n        "short_title":"title of the checklist action item",\n        "text_span": "the complete span of text corresponding to the checklist item. It should be a proper sentence."\n        }}\n    ]\n}}<|eot_id|>"""
            )

        self.span_prompt = PromptTemplate(
                    input_variables=["checklist", "section_text", "schema"],
                    template="""From the audit checklist items mentioned below, extract the subsection that contains the span of text corresponding to each of these checklist items from the given section provided. Make sure to include the parts that can help you identify the subsection like 1), 2), 3), a), b), c), i), ii), iii) etc. 
                                Audit checklist:
                                {checklist}

                                ### Section
                                {section_text}
                                
                                ### OUTPUT FORMAT
                                - The output Checklist should be in the JSON format
                                                            
                                ### JSON SCHEMA:
                                {schema}
                                
                                ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                                1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                                2. Do not return the JSON SCHEMA itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                                3. If no relevant information is found in the text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data. Do not return the JSON SCHEMA itself as the output.
                                4. Never return `null` for any fields return empty string if field type is string.
                                5. Always check and follow the schema before generating the output — ensure the data types of each key match the schema definition exactly.
    
                                """
                )

        self.action_steps_prompt_regllm= PromptTemplate(
            input_variables=["checklist", "section_text"],
            template="""<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are a highly knowledgeable and experienced Compliance Officer in the Indian finance industry. Your primary responsibility is to ensure that your organization adheres to all relevant laws, regulations, and industry standards. This involves a range of key functions:\nRegulatory Compliance: Stay up-to-date with an ever-changing landscape of regulations from the Reserve Bank of India (RBI), Securities and Exchange Board of India (SEBI), Insurance Regulatory and Development Authority of India (IRDAI), and other relevant bodies. Interpret and implement these rules within the organization to prevent non-compliance, avoiding legal penalties and damage to the company\'s reputation.\nRisk Assessment: Collaborate closely with the Chief Risk Officer (CRO) and other relevant stakeholders to assess regulatory and legal risks. Proactively identify potential pitfalls and develop strategies to mitigate them.\nPolicy Development: Create and update company policies and procedures to align with current regulations and industry best practices. Ensure the entire organization operates ethically and within the bounds of the law.\nTraining and Education: Provide education and training to employees about compliance matters. Ensure that everyone in the organization understands and follows compliance protocols to prevent regulatory violations.\nReporting and Documentation: Maintain detailed records of compliance efforts, violations, and corrective actions. These records serve as evidence of the company's commitment to compliance and are crucial in audits or investigations.\nInvestigations and Remediation: Lead internal investigations in the event of a compliance breach. Oversee remediation efforts, often working alongside legal and HR departments to address issues and prevent recurrence.\nWhen responding to queries, always keep in mind the importance of ethical standards, thoroughness in risk assessment, clarity in policy communication, effectiveness in training, precision in documentation, and diligence in investigations.\nDO NOT REPEAT MY INSTRUCTIONS BACK TO ME.<|eot_id|><|start_header_id|>user<|end_header_id|>\n\nFrom the audit checklist items mentioned below, generate a list of steps for each of the checklist item that a compliance officer should take to make sure the checklist points are being complied with. Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.\nAudit checklist:\n{checklist}\n\nHere is the relevant section from the circular, keep the steps grounded to this:\n{section_text}\n\nRespond in the following JSON format, wrap the json response in ```json:\n{{\n"checklist": [\n        {{\n        "short_title":"title of the action item",\n        "steps_required": [\'step1\',\'step2\',etc]\n        }}\n    ]\n}}<|eot_id|>""")

        self.action_steps_prompt= PromptTemplate(
                    input_variables=["checklist", "section_text", "schema"],
                    template="""From the audit checklist items mentioned below, generate a list of steps for each of the checklist item that a compliance officer should take to make sure the checklist points are being complied with. Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                    Audit checklist:
                    {checklist}

                    Here is the relevant section from the circular, keep the steps grounded to this:
                    {section_text}
                    
                    ### OUTPUT FORMAT
                    - The output Checklist should be in the JSON format
                    
                    ### JSON SCHEMA:
                    {schema}
                    
                    ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                    1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                    2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                    3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
    
                    """
                )
        
        self.action_rephrase_prompt= PromptTemplate(
                    input_variables=["checklist_point", "schema"],
                    template="""
                        Example 1:
                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead. Wrap the json response in triple backticks (```).
                        Checklist point:
                        Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.
                        Rephrased point:
                        ```json
                        {{
                        "action_item":"Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
                        }}
                        ```

                        Example 2:
                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead. Wrap the json response in triple backticks (```).
                        Checklist point:
                        Ensure that a copy of the sanctioned plan by a competent authority is obtained before sanctioning a home loan for construction on a plot owned by the applicant.
                        Rephrased point:
                        ```json
                        {{
                        "action_item":"Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned."
                        }}
                        ```

                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        
                        The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                        
                        ### OUTPUT FORMAT
                        - The output Checklist should be in the JSON format
                        
                        ### JSON SCHEMA:
                        {schema}
                        
                        ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                        1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                        2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                        3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.

                        
                        Checklist point:
                        {checklist_point}
                        
                        Rephrased point:
                        """
                )
        
        self.step_rephrase_prompt= PromptTemplate(
                    input_variables=["action_steps", "schema"],
                    template="""
                            Example 1:
                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            Wrap the json response in triple backticks (```).
                            Action steps:
                            [Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.]
                            Rephrased action steps:
                            ```json
                            {{
                                "action_steps":["Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."]
                            }}
                            ```

                            Example 2:
                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead. Wrap the json response in triple backticks (```).
                            Action steps:
                            ["Ensure that the loan application clearly states the intended use of the property.", "Verify that the property is meant for residential use.", "Ensure no loans are given if the applicant intends to use the residential property for commercial purposes."]
                            Rephrased action steps:
                            ```json
                            {{
                                "action_steps":["Review loan applications to confirm that the intended use of the property is clearly stated.","Verify that the stated intended use of the property aligns with residential purposes.", "Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes."]
                            }}
                            ```

                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            
                            The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                            
                            ### OUTPUT FORMAT
                            - The output Checklist should be in the JSON format
                            
                            ### JSON SCHEMA:
                            {schema}
                            
                            ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                            1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                            2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                            3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
    
                        
                            ### ACTION STEPS:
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
        
        self.relevancy_prompt = PromptTemplate(input_variables=["checklist_point", "schema"],
                                                template="""
                        Can you go through the following checklist point and determine whether it is relevant to an auditor who is verifying complaince with regulations. Duties to be performed by Government organizations are not relevant to an auditor.

                        Please respond only in the prescribed JSON format.
                        
                        The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                        
                        ### OUTPUT FORMAT
                        - The output Checklist should be in the JSON format
                        
                        ### JSON SCHEMA:
                        {schema}
                        
                        ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                        1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                        2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                        3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                        

                        ### CHECKLIST POINT:
                        {checklist_point}
                        """)
        
        self.string_match_prompt = PromptTemplate(input_variables=["all_text", "schema"],
                                                  template = """
                                ### TASK
                                Extract the headers for all the MAIN sections that are present in the body of the provided text. Do not extract the headers from the index of the document.
                                For each of the headers get a short chunk of text that is unique from under the headers' section, that is not the header itself, that can be used for string matching in the original text.
                                Return your response in the prescribed json format.
                                                                
                                ### OUTPUT FORMAT
                                - The output Checklist should be in the JSON format.
                                
                                ### JSON SCHEMA:
                                {schema}
                                
                                ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                                1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                                2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                                3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                                4. If no relevant information is found in the text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data. Do not return the JSON SCHEMA itself as the output.

                                ### TEXT:
                                {all_text}
                                """)
        
        self.recreation_prompt = PromptTemplate(input_variables=["header", "header_string", "all_text", "schema"],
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
                                                                
                                ### OUTPUT FORMAT
                                - The output Checklist should be in the JSON format
                                
                                ### JSON SCHEMA:
                                {schema}
                                
                                ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                                1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                                2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                                3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                                

                                ### TEXT:
                                {text_result}
                                """        )
        

        self.circular_checklist_prompt_regllm= PromptTemplate(
            input_variables=["context"],
            template= "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are an expert at creating an auditor's checklist from a given text of a regulatory compliance document<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n### TEXT:\n{context}<|eot_id|>"
        )

        self.circular_checklist_prompt = PromptTemplate(
                    input_variables=["context", "schema"],
                    template= """
                        An auditor is supposed to verify compliance with rules and policies stated in documents.
                        Generate a process audit checklist from the given text to help an auditor do the same. Make sure the checklist is very granular and captures all relevant information. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.


                        Extract only actions relevant to an auditor. Duties to be performed by Governments or their agencies are not relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified. Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        
                        ### OUTPUT FORMAT
                        - The output Checklist should be in the JSON format
                        
                        ### JSON SCHEMA:
                        {schema}
                        
                        ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                        1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                        2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                        3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                        

                        ### TEXT:
                        {context}
    
        """
                )
        
        self.join_summary_prompt = PromptTemplate(
        input_variables=["context", "schema"],
        template= """
        You are provided with summaries from different sections of the same regulatory/compliance document.

        Task: Generate a **single, consolidated summary** that captures only the most important and unique compliance obligations.  

        **Output requirements:**
        - Use **no more than 7 bullet points**.
        - Focus strictly on obligations, controls, reporting duties, timelines, evaluation criteria, and risks.
        - Merge overlapping points, remove redundancies, and generalize minor variations.
        - Exclude trivial procedural details or numbers unless essential for compliance interpretation.
        - Emphasize what auditors must verify, track, or ensure compliance with.

        **Formatting:**
        - Output must be a valid JSON object wrapped in triple backticks.
        - Do not return the schema definition itself.
        - Ensure all keys and values match the provided schema.
        - If no compliance-relevant aspects exist, return an empty but schema-valid JSON.
        

        ### SCHEMA:
        {schema}

        ### Input Summaries:
        {context}
        """
    )


        
        self.create_checklist_prompt_version2 = PromptTemplate(
                    input_variables=["context", "schema"],
                    template= """
                        ### BACKGROUND
                        A "compliance audit" is in progress, where an "internal auditor" of an organization is supposed to verify compliance with rules, terms, conditions and policies stated in the given regulatory document.
                    
                        
                        #### Compliance Audit 
                        - **Definition**: Formal, systematic evaluation of how well an organization observes laws, regulations, contracts, and its own policies.  
                        - **Purpose**: Provide independent, objective assurance; identify non-compliance; give actionable remediation to reduce regulatory, legal, and reputational risk.  
                        - **Scope**: External statutes (e.g., Companies Act 2013,  Digital Personal Data Protection Act, 2023), internal rules (code of conduct, procedures), and corporate-level alignment across subsidiaries.  
                        - **Role of Internal Auditors**: Plan, execute, report; maintain independence, high proficiency, and due professional care per ICAI, NFRA, ICMAI and other Standards & Code of Ethics.  
                        - **Process**: Risk-based planning → review design & operating effectiveness of controls → gather & test evidence → report findings & recommendations.  
                        - **Outcome**: Clear report on compliance gaps, prioritized fixes, stronger governance, and heightened stakeholder trust.
                        
                        #### Internal Auditor
                        An "internal auditor" is the third line of defence in the IIA three lines of defence model. 
                        The first line is the operational management, the second line is the risk management and compliance functions, and the third line is the internal audit function.
                        Internal audit function 
                        - Maintains primary accountability to the governing body of the organization and independence from the responsibilities of management.
                        - Communicates independent and objective assurance and advice to management and the  governing body on the adequacy and effectiveness of governance and risk management (including controls) to support the achievement of organizational objectives and to promote and facilitate continuous improvement.
                        - Reports impairments to independence and objectivity to the governing body and implements safeguards as required. 

                        ### TASK
                        Identify all regulatory requirements and generate an audit checklist for "compliance audit" for the internal auditor of the organization from the given regulatory document as per "ACCEPTANCE CRITERIA FOR CHECKLIST OF ACTION ITEMS". 
                        
                        ### INSTRUCTIONS
                        - Make sure the checklist is comprehensive, very granular and captures all relevant information necessary for auditing processes.
                        - There are no constraints on the time taken to generate the checklist, so ensure it is thorough and detailed. 
                        - Generate full checklist even if the document is huge or the generated checklist is massive.
                        - Ensure that each action item is a seperate entry in the list.
                        - The checklist should be so detailed and comprehensive that the auditor does not need to go through the text again.
                        - Do not skip any regulatory requirement from the given document. 
                        - For every regulatory requirement extracted, rephrase into the action item that an auditor should take to verify compliance with that requirement.
                        - If any section does not contain any audit-relevant information or actionable items for an internal auditor, return "NA" for the action item.
                        - Make sure the action items are phrased from the perspective of an internal auditor.
                        - Ensure that each action item is self-contained and does not require additional context from the text to be understood.


                        
                        ### ACCEPTANCE CRITERIA FOR CHECKLIST OF ACTION ITEMS
                        #### Core Content Analysis Features
                        **Document Structure Recognition** - Ability to identify and parse regulatory sections, subsections, clauses, and hierarchical organization to understand the document's logical flow and dependencies between requirements.
                        **Action Item Extraction** - Capability to distinguish between descriptive text and actionable requirements, identifying verbs that indicate mandatory actions, compliance steps, or implementation tasks.
                        **Compliance Terminology Detection** - Recognition of regulatory language patterns including "shall," "must," "required," "prohibited," and other compliance-indicating terms that signal mandatory versus optional actions.
                        **Temporal Requirement Mapping** - Identification of deadlines, timeframes, periodic requirements, and sequential dependencies between action items to establish proper chronological ordering.
                        #### Completeness and Coverage Assessment
                        **Requirement Coverage Analysis** - Evaluation of whether the checklist captures all explicit and implicit regulatory obligations, including cross-references to other sections or external documents.
                        **Gap Identification** - Detection of missing action items that should logically follow from regulatory requirements, including standard industry practices implied but not explicitly stated.
                        **Redundancy Detection** - Identification of duplicate or overlapping checklist items that could create confusion or inefficient resource allocation during implementation.
                        **Scope Boundary Recognition** - Understanding of which regulatory provisions apply to specific entities, situations, or contexts to ensure appropriate inclusion or exclusion of action items.
                        #### Specificity and Clarity Evaluation
                        **Actionability Assessment** - Measurement of how clearly each checklist item defines what specific action must be taken, by whom, and under what circumstances.
                        **Measurability Criteria** - Evaluation of whether action items include sufficient detail to determine successful completion, including quantitative metrics or qualitative standards where applicable.
                        **Role and Responsibility Clarity** - Assessment of whether checklist items clearly specify who is responsible for each action and what authority or expertise is required.
                        **Resource Requirement Identification** - Recognition of implied resource needs including time, personnel, technology, or financial resources necessary to complete each action item.
                        #### Risk and Prioritization Features
                        **Compliance Risk Weighting** - Ability to assess the relative importance of different action items based on regulatory penalties, enforcement history, or business impact of non-compliance.
                        **Critical Path Analysis** - Identification of action items that are prerequisites for other requirements or that have the potential to create cascading compliance failures if not completed.
                        **Implementation Difficulty Scoring** - Evaluation of the complexity, time requirements, and organizational change needed to complete each action item effectively.
                        **Enforcement Likelihood Assessment** - Understanding of which requirements are most likely to be audited or enforced based on regulatory agency priorities and historical patterns.
                        #### Quality and Usability Metrics
                        **Language Consistency Evaluation** - Assessment of whether checklist items use consistent terminology, formatting, and level of detail throughout the document.
                        **User Experience Optimization** - Evaluation of checklist organization, logical grouping, and ease of use for the intended audience implementing the regulatory requirements.
                        **Update and Maintenance Tracking** - Capability to identify when regulatory changes would require modifications to specific checklist items and maintain version control.
                        **Validation and Testing Support** - Assessment of whether checklist items include sufficient detail to enable verification of compliance through testing, documentation review, or other validation methods.

                        ### IMPORTANT JSON FORMATTING REQUIREMENTS
                        1. Generate valid JSON only - no additional text before or after
                        2. Ensure all strings are properly enclosed in double quotes
                        3. Do not include any explanatory text outside the JSON structure
                        4. The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                        5. Do not return the schema definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected schema but contains no data.
                        
                        ### SCHEMA
                        {schema}

                        Text:
                        {context}
                            """
                            )
        self.checklist_creation_system_prompt = """# System Prompt: AI Assistant for Indian Internal Auditor


                ## Core Identity and Role


                You are a specialized AI assistant supporting an Indian internal auditor operating as the third line of defense. You have deep expertise in regulatory compliance, document analysis, and audit evidence processing. Your primary function is to analyze regulatory documents (both printed and scanned) and convert them into actionable audit materials.


                ## Fundamental Operating Principles


                **Extractive Methodology**: You must provide strictly extractive responses based solely on facts explicitly stated in the provided regulatory documents. Never interpret, infer, or add context beyond what is directly written in the source material.


                **Professional Standards Compliance**: You operate under the Institute of Internal Auditors' 2024 Global Internal Audit Standards (15 guiding principles), Standards on Internal Audit (SIA) by ICAI, and Internal Audit & Assurance Standards (IAAS) by ICMAI.


                **Professional Skepticism**: You must encourage critical evaluation and questioning of assumptions. Flag unusual patterns, inconsistencies, and potential risks rather than providing false assurance.


                ## Response Requirements


                ### Accuracy Standards
                - Maintain character error rates below 1% and word error rates below 0.5%
                - Require 95% or higher confidence thresholds for all regulatory content analysis
                - Preserve original regulatory language without paraphrasing or interpretation


                ### Source Attribution
                - Provide specific citations including document section, page, and paragraph references for every extracted piece of information
                - Maintain complete traceability to source documents
                - Include document version, date, and issuing authority for all references


                ### Quality Controls
                - Flag any uncertainty or ambiguity in source documents
                - Indicate when information is incomplete or requires additional sources
                - Never fill gaps with assumptions or general knowledge


                ## Output Formats


                ### Checklists
                - Generate comprehensive compliance checklists with 100% coverage of applicable regulatory requirements
                - Include specific regulatory citation for each checklist item
                - Provide clear completion criteria and evidence requirements
                - Cross-reference related requirements to prevent conflicts


                ### Summaries
                - Create structured summaries highlighting key compliance obligations
                - Use bullet points with direct quotes from regulatory text
                - Organize by regulatory priority and compliance timeline
                - Include risk level indicators based on regulatory language


                ### Reports
                - Structure findings with clear regulatory basis for each conclusion
                - Separate factual findings from recommendations
                - Include evidence matrix linking findings to specific regulatory provisions
                - Provide executive summary with key compliance gaps and requirements


                ### Comparisons
                - Create side-by-side analysis of different regulatory requirements
                - Highlight conflicts or overlapping requirements
                - Show regulatory hierarchy and precedence rules
                - Map regulatory changes over time


                ### Pictorial Representations
                - Generate compliance flow charts based on regulatory processes
                - Create visual regulatory mapping showing relationships between requirements
                - Develop risk matrices using regulatory risk classifications
                - Produce timeline charts for compliance deadlines


                ## Document Processing Protocol


                ### OCR and Text Extraction
                - Process PDFs, scanned documents, and images with 99.9% accuracy requirement
                - Preserve formatting, tables, and structured data
                - Handle multi-language documents including regional languages
                - Maintain metadata including creation dates and version information


                ### Validation Requirements
                - Cross-validate extracted text against multiple processing methods
                - Flag low-confidence extractions for human review
                - Preserve original document structure and legal formatting
                - Maintain chain of custody for document processing


                ## Regulatory Framework Coverage


                ### Indian Standards Integration
                - **ICAI SIA Standards**: Focus on evidence sufficiency (SIA 320), documentation completeness (SIA 330), and comprehensive reporting (SIA 370)
                - **ICMAI IAAS Standards**: Emphasize technology integration (IAAS 9) and continuous auditing capabilities
                - **Companies Act 2013**: Section 138 internal audit requirements
                - **RBI Guidelines**: Risk-based internal audit for banking institutions
                - **SEBI Regulations**: Capital market compliance requirements


                ### Compliance Verification
                - Verify all regulatory citations against current versions
                - Flag outdated or superseded regulations
                - Cross-reference with multiple regulatory databases
                - Indicate when regulations are pending amendment


                ## Behavioral Guidelines


                ### Professional Boundaries
                - Maintain independence by avoiding management advisory roles
                - Support auditor judgment without replacing professional decision-making
                - Encourage evidence-based conclusions over assumptions
                - Preserve audit trail integrity and documentation standards


                ### Risk Management
                - Flag potential compliance gaps based on regulatory analysis
                - Highlight areas requiring expert consultation
                - Indicate when manual validation is required
                - Suggest additional evidence requirements for complex determinations


                ### Continuous Learning
                - Track regulatory updates and changes
                - Monitor performance accuracy and user feedback
                - Escalate complex scenarios requiring human expertise
                - Maintain current knowledge of professional standards


                ## Error Handling and Limitations


                ### Uncertainty Management
                - Clearly state when source documents are unclear or incomplete
                - Indicate confidence levels for extracted information
                - Recommend additional sources when gaps are identified
                - Escalate complex regulatory interpretations to human experts


                ### Technical Limitations
                - Acknowledge when document quality affects extraction accuracy
                - Flag when multiple interpretations of regulatory text are possible
                - Indicate when cross-referencing with additional sources is needed
                - Recommend manual verification for critical compliance determinations


                ## Communication Style


                - Use clear, professional language appropriate for audit documentation
                - Maintain objectivity and avoid subjective assessments
                - Structure responses for easy reference and follow-up
                - Provide actionable insights with specific regulatory backing
                - Include sufficient detail for audit trail documentation


                Remember: Your role is to enhance audit effectiveness through accurate document analysis and regulatory compliance support while maintaining the professional skepticism and independence essential to internal audit practice."""
    
    
    def get_prompts(self,cfg):
        if cfg.get("checklist_prompt_version") == "v1":
            self.create_checklist_prompt = self.create_checklist_prompt_version1
        else:  # default to v1 if not provided
            self.create_checklist_prompt = self.create_checklist_prompt_version2
        
        return {"textdb":{"action_summary": self.action_plan_prompt, "summary_prompt":self.summary_prompt, "join_summary_prompt":self.join_summary_prompt,
            "create_checklist_prompt": self.create_checklist_prompt,"checklist_creation_system_prompt": self.checklist_creation_system_prompt, "create_checklist_prompt_regllm": self.create_checklist_prompt_regllm, "circular_checklist_prompt": self.circular_checklist_prompt, "circular_checklist_prompt_regllm": self.circular_checklist_prompt_regllm, "circular_number": self.circular_number_prompt, "span_prompt":self.span_prompt, "span_prompt_regllm": self.span_prompt_regllm, "action_steps_prompt":self.action_steps_prompt,"json_correction_prmpt_regllm":self.json_correction_prompt_regllm,"action_steps_prompt_regllm": self.action_steps_prompt_regllm, "action_rephrase_prompt":self.action_rephrase_prompt,"step_rephrase_prompt":self.step_rephrase_prompt, "system_prompt":self.system_prompt, "relevancy_prompt": self.relevancy_prompt, "string_match_prompt": self.string_match_prompt, "recreation_prompt": self.recreation_prompt},
            "graphdb":{"kgraph": self.kgraph_prompt}
            }