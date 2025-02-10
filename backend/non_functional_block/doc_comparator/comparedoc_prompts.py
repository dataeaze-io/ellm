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

        self.system_prompt_diff = """
            Given 2 text, named Template text, and Agreement Text, find the difference, extra information and changes in both texts.
            Don't consider spelling mistakes, typing errors as the difference.
            Just return the differences in output.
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
            
        self.system_prompt_status = """
            Given 2 sentence, named "SENTENCE 1" and "SENTENCE 2",
            Find if the meaning of both SENTENCE is exactly same or not.
            Consider 3 levels of matching:
            1. EXACT : both sentence means exact the same thing, and have minimal deviation.
            2. SIMILAR : both sentecne have same content, but one sentence have some extra information. 
                And meaning of both the sentences must be exactly the same, even close meaning should not be considered as SIMILAR.
                For sentences to be SIMILAR, meaning of the sentences must be exactly the same while not having exactly the same content.
            3. DIFFERENT : contents of both sentence are not same.

            EXACT match is the case when both the sentecne mean exactly the same thing,
            while for SIMILAR, there should be some common part in both of the sentences, 
            need not to be exactly the same meaning but meaning close to each other. 
            Like some extra details are added (Like appartment details, name, date, address, payment sum, payment %,  etc) or missing in one section, then those should be SIMILAR sections.

            If none of the above case, then classify them as DIFFERENT.
            Also explain your thought process.
            Return a JSON, formatted like :
            ```json
            {{
                "similarity" : Exact/Similar/Different.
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