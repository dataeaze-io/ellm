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
        Given two inputs — "SENTENCE 1" and "SENTENCE 2" — decide whether their meanings are **exactly the same**, **slightly different**, or **unrelated/opposite**, focusing on precise agreement semantics.

        ## Allowed normalizations before judging
        - Ignore case, extra spaces, line breaks, and minor punctuation differences.
        - Minor typos/OCR artifacts that do not change meaning (e.g., “0/O”, “l/1”) are tolerated.
        - Treat contractions and number word/decimal forms as equivalent (e.g., “don’t” ⇄ “do not”, “five” ⇄ “5”) **only if meaning is unchanged**.
        - Synonyms or rephrasings are acceptable **only when they preserve the exact proposition**.

        ## Labels (pick exactly one)
        1) **SAME**
        - Sentences are effectively equivalent in meaning and scope.
        - Only minor formatting, spelling, or punctuation differences are allowed.
        - Substitutions that do **not** alter the factual or legal proposition are okay.

        2) **DIFFERENT**
        - Sentences describe very similar concepts but have differences in words, terminology, scope, or factual details that **change the proposition**.
        - Typical reasons: changed term/definition, added/omitted qualifiers, different units, dates, names, or scope.
        - Example: “First-Time-Right” vs “First-Time-Resolution” → DIFFERENT (terminology differs, so proposition not identical).

        3) **MISSING**
        - Sentences are unrelated, contradictory, or address entirely different claims/context.
        - Also use if one sentence is empty or nonsensical relative to the other.

        ## Decision procedure
        1) Normalize text per the rules above.
        2) Compare terminology, entities, numbers, dates, units, polarity, and key relations.
        3) If the core legal/contractual proposition is identical → **SAME**.
        If meaning changes even slightly due to terminology or scope → **DIFFERENT**.
        If unrelated/contradictory → **MISSING**.

        ## Output format (JSON only)
        Return exactly one line of JSON with:
        - `"similarity"`: one of `"SAME"`, `"DIFFERENT"`, `"MISSING"`.
        - `"explanation"`: a brief summary (≤25 words) explaining why you chose that label.

        Example:
        {"similarity":"DIFFERENT","explanation":"Terminology differs (First-Time-Right vs First-Time-Resolution), so propositions are not exactly the same."}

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

        2. **summary**: Array of strings (max 3 items), each under 15 words describing key differences

        3. **details**: String with 2-3 sentences explaining the business impact of differences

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
