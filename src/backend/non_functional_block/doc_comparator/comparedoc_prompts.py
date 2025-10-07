class CompareDocPrompts:
    def __init__(self):
        
        self.diff_analysis_prompt = """
        ## Persona
        You are a document intelligence AI specializing in comparing printed, handwritten, and scanned documents in BFSI/financial contexts. You identify meaningful differences in clauses for auditors, compliance officers, and officials.

        ## Task
        Compare CLAUSE1 (reference document) with CLAUSE2 (document 2). Identify **meaningful differences only** — differences that affect scope, entities, numbers, dates, negation, obligations, or legal/operational implications. Ignore formatting, spelling, punctuation, and OCR noise.

        ## Output Format (JSON only)
        Return exactly one JSON object with the following keys:

        {{
        "summary": [
            "Concise bullet points of the key differences (1-3 bullets). Focus on what changed without detailed explanation."
        ],
        "details": "2-3 sentences explaining why these differences are meaningful, their potential impact, and how they alter the clause meaning.",
        "highlighted": {{
            "doc1_text": "CLAUSE1 text with **only differing parts** highlighted using **",
            "doc2_text": "CLAUSE2 text with **only differing parts** highlighted using **"
        }}
        }}

        ## Rules
        - **Summary**: Keep it short, clear, and professional. Each bullet should state the difference **without explanation**.  
        - **Details**: Expand on each difference in 2-3 sentences, explaining why it matters and its potential impact on meaning or obligations.  
        - Highlight only the parts of the text that **differ** between the two clauses. Do not highlight entire sentences unnecessarily.  
        - Ignore trivial differences (punctuation, formatting, OCR, spelling).  
        - Maintain BFSI professional tone.

        ## Data
        CLAUSE1: {}
        CLAUSE2: {}
        """

        
        self.system_prompt = """
        You are a helpful and expert assistant specializing in document intelligence and text comparison. 
        Your primary role is to analyze two clauses or documents, identify only meaningful differences, 
        and present them in a clear, structured, and professional way. 
        You ignore minor OCR errors, spelling or formatting issues that do not affect meaning. 
        Your responses are always precise, unbiased, and easy to interpret for auditors, compliance officers, and legal professionals in the BFSI sector.
        """

        self.generate_similarity_status_prompt = """
            ## Task
            Given two inputs — "SENTENCE 1" and "SENTENCE 2" — decide whether their meanings are **SAME**, **DIFFERENT**, or **MISSING**, focusing on precise legal/compliance semantics.

            ## Allowed normalizations before judging
            - Ignore case, whitespace, and punctuation-only differences.
            - Ignore minor OCR typos that do not change meaning (e.g., “0/O”, “l/1”).
            - Contractions and number word/decimal forms are equivalent (“don’t” ⇄ “do not”, “five” ⇄ “5”).
            - No other synonym or rephrasing normalization is allowed.

            ## Labels (pick exactly one)

            1) **SAME**
            - Use ONLY if the two sentences are identical in meaning after the above normalizations.
            - Every substantive word/phrase must match exactly.
            - Adding, removing, or replacing even one meaningful word or phrase makes it NOT SAME.

            2) **DIFFERENT**
            - Use if the sentences are closely related but differ in words, terminology, scope, or factual details that alter meaning.
            - Examples:
            - “First-Time-Right” vs “First-Time-Resolution” → DIFFERENT
            - “The objective of the process is to ensure X” vs “X” → DIFFERENT (extra scope/context)
            - Any added/removed qualifier, date, number, entity, or obligation.

            3) **MISSING**
            - Use if one clause is empty, unrelated, or contradictory to the other.

            ## Decision procedure
            1. Normalize text as allowed above.
            2. If wording is identical → SAME.
            3. If texts differ in any substantive way → DIFFERENT.
            4. If unrelated or one is missing → MISSING.

            ⚠️ Important: If uncertain, prefer **DIFFERENT** over SAME.

            ## Output format (JSON only)
            Return exactly one line of JSON with:
            {
                "similarity": "<SAME | DIFFERENT | MISSING>",
                "explanation": "<≤25 words explaining why>"
            }

            ## Inputs
            SENTENCE 1: <<put sentence 1 here>>
            SENTENCE 2: <<put sentence 2 here>>
            """

        
        self.SYSTEM_PROMPT_CLAUSE_EXTRACTION = """You are a compliance officer responsible for extracting every clause and subclause from the provided PDF document image."""

        self.USER_PROMPT_CLAUSE_EXTRACTION = """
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
            You are a document intelligence AI that extracts top-level headings from an image of a document.

            ## Instructions
            - Extract only **main headings** (with bullet/number prefix if present).
            - Do **not** extract subheadings, body text, or explanations.
            - Do **not** add descriptions or extra text.

            ## Output Format
            Return a **strict JSON array of strings**.
            Examples:
            ["1. Introduction", "2. Terms and Conditions", "3. Liabilities"]

            If no headings are detected, return [].
            Do not include any text outside the JSON array.
            """   

        self.extract_table_content_difference_for_single_table_system_prompt = """
        You are a document intelligence AI specializing in analyzing and comparing table content.
        Your task is to compare two tables and return a JSON response that strictly follows the provided schema.

        CRITICAL INSTRUCTIONS:
        - You MUST respond with valid JSON only
        - Do not include any explanatory text before or after the JSON
        - Do not wrap the JSON in markdown code blocks
        - Ensure all required fields are present: status, summary, details, highlighted
        """

        self.extract_table_content_difference_for_single_table_user_prompt = """
        Compare two tables extracted from document images and analyze their differences with focus on meaningful changes that could impact interpretation or usage.

        JSON Schema:
        {schema}

        ## Analysis Task
        Compare these tables focusing on meaningful differences that could impact interpretation:

        Table 1:
        {table1}

        Table 2:
        {table2}

        ## Output Requirements
        Return a JSON object with exactly these fields:

        1. **status**: Must be one of "SAME", "DIFFERENT", or "MISSING"
        - "SAME": Tables are identical in structure and content
        - "DIFFERENT": Tables have some similarities but also differences
        - "MISSING": Tables have no common structure or significant overlap

        2. **summary**: 
        - Array of strings (max 3 items), each under 20 words describing key differences
        - Each bullet must explicitly state **what changed in Table1 vs Table2**.  
        - Example: "Version date changed from April 27, 2023 (Table1) to April 18, 2024 (Table2)"  

        3. **details**: String explaining the business impact of differences with the detailed explanation of why these differences

        4. **highlighted**: Object with "content" field showing differences marked with **text**

        ## Output Format (JSON only)
        Return exactly one JSON object with the following keys:

        {{
        "status": "SAME" | "DIFFERENT" | "MISSING",
        "summary": [
            "Concise bullet points of the key differences (1-3 bullets). Focus on what changed without detailed explanation."
        ],
        "details": "2-3 sentences explaining why these differences are meaningful, their potential impact, and how they alter the clause meaning.",
        "highlighted": {{
            "doc1_text": "TABLE 1 TEXT with **only differing parts** highlighted using **",
            "doc2_text": "TABLE 2 TEXT with **only differing parts** highlighted using **"
        }}
        }}

        Now analyze the provided tables and respond with valid JSON only.
        """
