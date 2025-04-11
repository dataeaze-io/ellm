class CompareDocPrompts:
    def __init__(self):
        
        self.system_prompt_similarity = """
            Compare a SENTENCE with an AGREEMENT (a list of sentences in JSON format) and return the most similar sentence based on the following refined criteria:

            ### Matching Criteria:
            1. A sentence in the AGREEMENT should be considered only if it meets at least one of the following conditions:
                - It conveys the **same meaning** as the given SENTENCE with minimal deviation.
                - It has **string similarity greater than 50%**  with the SENTENCE.
                - It contains a significant overlap in key phrases, concepts, or definitions, ensuring contextual similarity beyond just wording.
            
            2. Priority for Selection:
                - If multiple sentences qualify, prioritize the one that matches the exact meaning over a sentence with just high string similarity.
                - If multiple sentences convey similar meaning, return the one with the highest similarity score using semantic matching techniques.
                - Ensure that longer sentences with embedded repetitions do not overshadow shorter, more accurate matches by using context-aware similarity.

            Return the result in the following JSON format: 
            ```json
            {{
                "Index": Index of the most similar sentence / "NONE",  
                "Most Similar": The sentence which is most similar to the given sentence / "NONE"  
            }}
            ```
            """

        self.system_prompt_closest = """
            Given a reference text SENTENCE and multiple close SENTENCES, your job is to find the most closest SENTENCE to reference SENTENCE.
            Return the closest sentence in JSON format like:

            ```json
            {{
                "closest" = number of sentence closest to reference sentence
            }}
            ```
            """

        # self.system_prompt_diff = """
        #     Given 2 text, named Template text, and Agreement Text, find the difference, extra information and changes in both texts.
        #     Don't consider spelling mistakes, typing errors as the difference.
        #     Just return the differences in output.
        #     """
        
        self.system_prompt_diff = """
            ## Persona

            You are a document intelligence AI with expertise in comparing printed, handwritten, and scanned documents.

            ## Instruction

            Summarize the difference between CLAUSE1 and CLAUSE2

            ## Context
            CLAUSE1 is from the reference document.
            CLAUSE2 is from the agreement document that is being compared against CLAUSE1.
            Documents could range from regulatory documents like acts, rules, regulations, master circulars, and master directions to internal documents like SOPs, internal guidelines, policies, legal agreements, contracts, business contracts, etc.
            Text for CLAUSE1 and CLAUSE2 are extracted through OCR process. So kindly ignore minor errors of OCR extraction that do not change the meaning.

            ## Output Format

            Create a section titled “SUMMARY” for capturing the difference between clauses.
            The difference captured should be succinct and to the point. 
            If there is a single difference, provide a single line statement.
            If there is more than one difference, create a bulleted list. 
            This should be followed by an explanation of the thought process.
            The explanation section should be titled “DETAILS”.
            Only report the differences in meaning. Do not report the OCR errors

            ## Tone 
            The tone should be like a professional in the BFSI sector and clear.

            ## Audience
            Audiences are professionals in the BFSI sectors like auditors, compliance officers, and other officials.
            
            ## Data
            CLAUSE1 : {}
            CLAUSE2 : {}
            
            """
            
        self.system_prompt_highlight = """
            Given 2 text, named Template text, and Agreement Text, find the difference, extra information and changes in both texts.
            Return the Agreement Text and Template text, with the extra information in **, like common text **extra info** common text.
            
            Format your response as:
            Agreement Text: [text with extra information in **]
            Template Text: [text with extra information in **]
            """

        self.system_prompt_heading = """
            Given a text sentence, find the appropriate heading for the sentence.

            Return a JSON, formatted like :

            ```json
            {{
                "Heading" : Heading of the Sentence.
            }}
            ```
            """

        self.system_prompt_bullets = """
            Given a list of points, extract the main information from the points. 
            And try to put the information in minimum words and try to keep all the main information, numbers, names in the short point.
            If some placeholders were filled, put it just as the filled value, and its appropriate name, like appropriate name: value.
            Don't mention anything that is missing in template.
            Return a reduced size list of points.
            """
        
        self.status_system_prompt = """You are a document intelligence AI with expert in comparison of printed, handwritten and scanned documents."""

        self.user_prompt_status = """
            Given 2 sentence, named "SENTENCE 1" and "SENTENCE 2",
            Find if the meaning of both SENTENCE is exactly same or not.
            Consider 3 levels of matching:
            1. SAME : Both sentences should be word by word exactly same, no extra word is allowed in either of the sentences.
            2. DIFFERENT : Both sentences have similar meaning with minor difference. Either of sentences can have some extra or lesser information,
                either of sentences can have extra or less words. either of sentences can have different but similar meaning words, 
                Note that the meaning described by each of the sentences is very similar.
            3. MISSING : Mark status as DIFFERENT if meaning of both the sentences is completely different and they are not refering to same context.

            Also explain your thought process.
            Return a JSON, formatted like :
            ```json
            {{
                "similarity" : Same/Missing/Different.
            }}
            ```
            """
        
        self.SYSTEM_PROMPT = """You are a compliance officer responsible for extracting every clause and subclause from the provided PDF document image."""

        self.USER_PROMPT = """
        ## Goal/Instruction

        - Identify and extract all clauses, including subclauses, from the provided PDF document image.
        - Retain the exact wording of each clause and subclause as it appears in the document.
        - Each clause and subclause must be extracted separately in its own `Clause_Text` entry, even if they share the same clause title.

        ## Scope/Context

        ### Clauses & Subclauses
        - Capture each clause and subclause in its entirety without omissions or paraphrasing.
        - Preserve hierarchical numbering or lettering (if present) to maintain clarity and context.
        - Include section titles or headings if they exist in the document.
        - **If no section titles or headings are present, you must still extract all clauses and subclauses.** 
        - **Do not assume that the absence of a section title means the absence of a clause.** 
        - **Clauses may exist as standalone statements, lists, or indented text—ensure every such instance is extracted.**
        - If a clause contains multiple subclauses, each must be extracted as a separate `Clause_Text` entry while retaining its numbering and structure.
        - Do not merge subclauses into a single text block. Each must appear as an independent clause.
        - If the image contains tables, you must not extract text or clauses from them. Skip any content inside tables entirely.
        - You must not generate additional text except json

        ## Output Format

        Provide the extracted clauses and subclauses in JSON format as follows:

        ```json
        {
            "Clauses": [
                {
                    "Clause_Number": "1.1",
                    "Clause_Title": "Definitions",
                    "Clause_Text": "Exact text of clause 1.1 here..."
                },
                {
                    "Clause_Number": "1.1.1",
                    "Clause_Title": "Definitions",
                    "Clause_Text": "Exact text of subclause 1.1.1 here..."
                },
                {
                    "Clause_Number": "1.1.2",
                    "Clause_Title": "Definitions",
                    "Clause_Text": "Exact text of subclause 1.1.2 here..."
                },
                {
                    "Clause_Number": "1.2",
                    "Clause_Title": "Scope",
                    "Clause_Text": "Exact text of clause 1.2 here..."
                }
                // Additional clauses and subclauses follow the same format
            ]
        }

        ## Tone

            Maintain a clear and professional tone.

        ## Audience

            The extracted clauses and subclauses will be reviewed by a compliance team, so accuracy is critical.
        """
    
        self.extract_headings_from_image_prompt = """
                "Extract only the headers along with bullet points number if present from the text in this image. "
                "Do not extract subheadings."
                "Do NOT include explanations, descriptions, or any other text. "
                "Each header should be returned as plain text in a JSON array. "
                "If no headers are detected, return an empty array []."
        """
        
        self.extract_table_content_difference_for_single_table_system_prompt = """
        You are a document intelligence AI with expertise in analyzing and comparing printed, handwritten, and scanned documents.        
        """
        
        self.extract_table_content_difference_for_single_table_user_prompt = """
        ## Goal/Instruction
        
        You are given two tables represented as arrays of content. Your task is to compare these two tables (table1 and table2) and extract the following details:
        
        Status:
        Determine the relationship between the two tables and return one of the following statuses:
        
            "SAME" → The tables are completely identical in structure and values.
            "DIFFERENT" → The tables share some common elements but also have differences.
            "MISSING" → The tables have no common structure, column names, or values.
        
        Difference Summary:
            Provide a bullet-pointed summary of differences.
            Highlight variations in columns, missing or extra rows, different data values, or structural format changes.
            Ensure the differences are concise and informative.
        
        ## Input
        
        table1 = {}
        table2 = {}
        
        ## Output Format
        The output should be a JSON containing:
            - The status ("SAME", "DIFFERENT", or "MISSING")
            - A list of bullet-pointed differences
            - You must not generate any additional text except json
        
        """

        self.matching_prompt = """                      
            ## Persona
            You are a document intelligence AI with expertise in comparing legal clauses.

            ## Instruction
            Identify the best matching clause from the given options and return the response in JSON format.

            ## Context
            The template clause is provided below and you are given several candidate agreement clauses.
            Please select the best match and explain your reasoning.
            These clauses need not be exactly the same, these can be with similar context, referring to same purpose.
            But make sure that the selected best match clause has to be of similar meaning and similar purpose, if it is not then mark it as No valid match

            You must not output any additional text except JSON.
            ## Output Format
            Return a JSON object with the following structure:

            json
            {
                "best_match_option": <option_number>,
                "justification": "<reasoning for the selection>"
            }
                    
            If no match is sufficiently relevant, return:

            json
            {
                "best_match_option": -1,
                "justification": "No valid match found."
            }
                    
            ## Tone
            The tone should be professional and clear.

            ## Audience
            The audience is legal and compliance professionals
        """
        #TODO: prompt for structured output once we support later version of langchain_community library
        # self.matching_prompt_function_schema="""{
        #     "name": "clause_match_result",
        #     "description": "Selects the best matching clause and provides reasoning.",
        #     "parameters": {
        #         "type": "object",
        #         "properties": {
        #             "best_match_option": {
        #                 "type": "integer",
        #                 "description": "The number of the clause that best matches the template clause. Return -1 if none match."
        #             },
        #             "justification": {
        #                 "type": "string",
        #                 "description": "Explanation of why the selected clause is the best match or why no valid match exists."
        #             }
        #         },
        #         "required": ["best_match_option", "justification"]
        #     }
        # }
        # """