from src.backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
import pandas as pd
import re
from concurrent.futures import ThreadPoolExecutor
import multiprocessing
from src.backend.non_functional_block.doc_comparator.table_extraction import TableExtract
from src.backend.utils.tracer import trace

class ClauseComparator:
    def __init__(self, generator,cfg):
        self.generator = generator
        self.prompt = CompareDocPrompts()
        self.num_cores = multiprocessing.cpu_count()
        self.cfg = cfg
        self.table_extract = TableExtract(self.cfg,self.generator)
        
    def add_status(self:"ClauseComparator",df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds a status column to the DataFrame by processing it in parallel.
        
        Args:
            df (DataFrame): The input DataFrame.
        
        Returns:
            DataFrame: Updated DataFrame with status information.
        """
        try:
            df = self.get_status_from_model_parallel(df)
            return df
        except KeyError as e:
            print(f"add status Error: {e}")
    
    def get_status_from_model_parallel(self:"ClauseComparator", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes the DataFrame to add similarity status in parallel.
        
        Args:
            df (pd.DataFrame): The DataFrame containing 'Template' and 'Agreement' columns.
            max_workers (int, optional): The maximum number of worker threads. Defaults to 4.
        
        Returns:
            pd.DataFrame: The DataFrame with the 'Similarity' column added.
        """
        try:
            def process_row(row):
                template_text = row['Template']
                agreement_text = row['Agreement']
                result_text = self.gen_status(self.prompt.user_prompt_status, template_text, agreement_text)
                sim_value = self.extract_similarity(result_text)
                return sim_value

            with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
                differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
            df["Similarity"] = differences
            df.loc[df["Similarity"].astype(str).str.lower() == "missing", "Agreement"] = ""
            df.loc[df["Similarity"].astype(str).str.lower() == "missing", "doc2_page_num"] = ""
            df.loc[df["Similarity"].astype(str).str.lower() == "missing", "doc2_bb"] = ""
            # df.loc[df["Similarity"].astype(str).str.lower() == "missing", "doc2_clause_type"] = ""
            if "Similarity" in df.columns:
                df["Similarity"] = df["Similarity"].fillna("").astype(str).str.lower()
            else:
                raise KeyError("The column 'Similarity' does not exist in the DataFrame.")
            return df
        except KeyError as e:
            print(f"get_status_from_model_parallel Error : {e}")
    
    def gen_status(self:"ClauseComparator", system_prompt:str, template_text:str, agreement_text:str) -> str:
        """
        Generates a response comparing two sentences and logs the output.

        Args:
            system_prompt (str): The system instruction for guiding the response generation.
            template_text (str): The reference sentence (template) for comparison.
            agreement_text (str): The sentence from the agreement document to be compared.

        Returns:
            str: The generated response comparing the two sentences.

        Logs:
            - Logs the input sentences and generated response to 'output_log.txt'.
        """
        # messages = [
        #     ("system", system_prompt),
        #     ("human", f"SENTENCE 1 : {template_text} \n\n SENTENCE 2 : {agreement_text}"),
        # ]
        messages = [
            {"role": "system",
            "content" : self.prompt.status_system_prompt},
            {"role":"user",
            "content": f"""{self.prompt.user_prompt_status}
            
            SENTENCE 1 : {template_text} 
            
            
            SENTENCE 2 : {agreement_text}
            """
            }
        ]
        response = self.generator.generate_response(messages,feature = "COMPARE_DOCUMENT")
        return response
    
    def extract_similarity(self:"ClauseComparator",text:str) -> str:
        """
        Extracts the similarity value from the provided text.
        It looks for a pattern like:
        "similarity" : "Exact"  or  "similarity" : Different
        and returns the captured value.
        """
        try:
            pattern = r'"similarity"\s*:\s*"?(\w+)"?'
            match = re.search(pattern, text)
            if match:
                return match.group(1)
            return None
        except Exception as e:
            print(f"extract_similarity Error : {e}")
    
    @trace
    def get_differences(self:"ClauseComparator", df: pd.DataFrame, matched_ids, unmatched_agreement,
                    doc1_json_file_path, doc2_json_file_path, doc1_local_pdf_path, doc2_local_pdf_path) -> pd.DataFrame:
        try:
            status_df = self.add_status(df)    
            concat_df = self.get_absent_clause(status_df,matched_ids,unmatched_agreement)
            highlight_df = self.add_diff_highlight_col(concat_df)
            bullet_df = self.add_bullets(highlight_df)
            return bullet_df
        except Exception as e:  
            print(f"get_differences Error : {e}")
    
    def get_clause_text(self, clause):
        """
        Converts a clause into a single string, with robust handling of different input types.
        If the input is a dictionary, it extracts the value of the 'clause' key.
        """
        if isinstance(clause, dict):
            return clause.get("clause", "")
        elif isinstance(clause, str):
            return clause
        elif isinstance(clause, list):
            flattened = []
            for item in clause:
                if isinstance(item, list):
                    # Join the row (list of cell texts) into a single string.
                    flattened.append(" ".join(map(str, item)))
                else:
                    flattened.append(str(item))
            return " ".join(flattened)
        else:
            return str(clause)
    
    def get_clause_page_num(self,clause):
        return clause.get("page_num")

    def get_clause_bb_box(self,clause):
        return clause.get("bb_box")
    
    def get_clause_type(self,clause):
        return clause.get("type")
    
    
    def get_absent_clause(self, df: pd.DataFrame, matched_ids, unmatched_agreement):
        """
        Identifies clauses from the agreement document that are not present in the template.
        
        Args:
            df (pd.DataFrame): DataFrame containing matched clauses
            matched_ids: IDs of clauses that have been matched (not used in current implementation)
            unmatched_agreement: List of clauses from the agreement that didn't match with template
            
        Returns:
            pd.DataFrame: Original DataFrame with added rows for absent clauses
        """
        try:
            # Create a set of existing agreement texts for faster lookups
            existing_agreement_texts = set(df['Agreement'].astype(str).tolist())
            
            # Extract and collect unique unmatched clauses
            unique_unmatched = []
            seen_texts = set()
            
            for clause in unmatched_agreement:
                clause_text = self.get_clause_text(clause)
                
                # Skip empty clauses or clauses we've already seen
                if not clause_text or clause_text in seen_texts:
                    continue
                    
                # Mark this text as seen
                seen_texts.add(clause_text)
                
                # Skip clauses that are already in the DataFrame
                if clause_text in existing_agreement_texts:
                    continue
                    
                # Get additional metadata
                clause_page_num = self.get_clause_page_num(clause)
                clause_bb_box = self.get_clause_bb_box(clause)
                clause_type = self.get_clause_type(clause)  # Fixed typo in method name
                
                unique_unmatched.append((clause_text, clause_page_num, clause_bb_box, clause_type))
            
            # Create DataFrame for absent clauses
            if unique_unmatched:
                absent = [
                    ("", ele[0], "NEW", ele[1], ele[2], "", "", "", ele[3]) 
                    for ele in unique_unmatched
                ]
                
                df_ab = pd.DataFrame(
                    absent, 
                    columns=[
                        'Template', 'Agreement', 'Similarity', 
                        "doc2_page_num", "doc2_bb", 
                        "doc1_page_num", "doc1_bb", 
                        "doc1_clause_type", "doc2_clause_type"
                    ]
                )
                
                # Concatenate with the main df
                return pd.concat([df, df_ab], ignore_index=True)
            
            return df
            
        except Exception as e:
            print(f"get_absent_clause Error: {e}")
            return df
    
    def add_diff_highlight_col(self:"ClauseComparator", df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds a difference highlight column to the given DataFrame.

        Args:
            df (pd.DataFrame): Input DataFrame containing document comparison data.
        
        Returns:
            pd.DataFrame: DataFrame with added difference highlight column.
        """
        df = self.get_diff_from_model_parallel(df)
        df = self.get_highlight_from_model_parallel(df)
        return df
    
    def get_diff_from_model_parallel(self:"ClauseComparator", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes a DataFrame to compute differences between 'Template' and 'Agreement' texts 
        for rows where 'Similarity' is 'similar', using a parallel execution approach.

        Args:
            self (Comparedoc): The instance of the Comparedoc class.
            df (pd.DataFrame): A DataFrame containing the following columns:
                - 'Template' (str): The template text.
                - 'Agreement' (str): The agreement text.
                - 'Similarity' (str, optional): A similarity indicator, expected to be 'similar' for comparison.

        Returns:
            pd.DataFrame: The input DataFrame with an additional 'Difference' column containing 
            the computed differences for applicable rows.
        """
        try:
            def process_row(row):
                template_text = row['Template']
                agreement_text = row['Agreement']
                similarity = (row.get('Similarity') or "").strip().lower()
                if not agreement_text or similarity != "different" :
                    return ""
                return self.gen_response_diff( self.prompt.system_prompt_diff, template_text, agreement_text)
            
            with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
                differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
            df['Difference'] = differences
            return df
        except Exception as e:
            print(f"get_diff_from_model_parallel Error : {e}")
    
    def gen_response_diff(self:"ClauseComparator", system_prompt:str, template_text:str, agreement_text:str) -> str:
        """
        Generates a response comparing two text sentences using an AI-based generator.

        Args:
            system_prompt (str): The system instruction for guiding the response generation.
            template_text (str): The reference sentence (template) for comparison.
            agreement_text (str): The sentence from the agreement document to be compared.

        Returns:
            str: The generated response comparing the two sentences.

        """
        messages = [
                {"role": "system", "content": self.prompt.status_system_prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": system_prompt.format(template_text,agreement_text)
                            
                        },
                    ],
                }
            ]
    
        response = self.generator.generate_response(messages,feature = "COMPARE_DOCUMENT")
        return response
    
    def get_highlight_from_model_parallel(self:"ClauseComparator", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes a DataFrame in parallel to generate highlights based on template and agreement similarity.
        
        Args:
            df (DataFrame): Input DataFrame containing 'Template', 'Agreement', and 'Similarity' columns.
        
        Returns:
            DataFrame: Updated DataFrame with a new column 'highlights'.
        """
        def process_row(row):
            # template_text, agreement_text, similarity = row['Template'], row['Agreement'], row["Similarity"]
            template_text = row['Template']
            agreement_text = row['Agreement']
            similarity = (row.get('Similarity') or "").strip().lower()
            
            # if len(agreement_text) == 0 or similarity != "similar":
            if not agreement_text or similarity != "different":
                return ""
            return self.gen_response_highlights(self.prompt.system_prompt_highlight,template_text, agreement_text)
    
        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        df['highlights'] = differences
        return df
    
    def gen_response_highlights(self:"ClauseComparator",system_prompt:str,template_text:str, agreement_text:str) -> str:
        """
        Generates response highlights based on the provided system prompt, template text, and agreement text.
        
        Args:
            system_prompt (str): The system-generated prompt for response generation.
            template_text (str): The template text to compare.
            agreement_text (str): The agreement text to compare.
        
        Returns:
            str: The generated response highlights.
        """
        messages = [
                        ( "system", system_prompt ),
                        ("human", f"SENTENCE 1 : {template_text} \n\n SENTENCE 2 : {agreement_text}"),
                    ]
        response = self.generator.generate_response(messages,feature = "COMPARE_DOCUMENT")
        return  response
    
    def add_bullets(self:"ClauseComparator", df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds bullet points to the given DataFrame.

        Args:
            df (pd.DataFrame): Input DataFrame containing differences.
        
        Returns:
            pd.DataFrame: DataFrame with extracted bullet points.
        """
        df = self.get_bullets_from_model_parallel( df)
        return df
    
    def get_bullets_from_model_parallel(self:"ClauseComparator", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes a DataFrame in parallel to extract bullet points from differences.
        
        Args:
            df (DataFrame): Input DataFrame containing 'Difference' column.
        
        Returns:
            DataFrame: Updated DataFrame with a new column 'Bullets'.
        """
        try:
            def process_row(row):
                text = row['Difference']
                if not text:
                # if len(text) ==0 :
                    return ""
                return self.gen_bullets(self.prompt.system_prompt_bullets,text)
            with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
                differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
            df['Bullets'] = differences
            return df
        except Exception as e:
            print(f"get_bullets_from_model_parallel Error: {e}")
    
    def gen_bullets(self:"ClauseComparator", system_prompt, text):
        """
        Generates bullet points summarizing the given text using an AI-based generator.

        Args:
            system_prompt (str): The system instruction for guiding the response generation.
            text (str): The input text to be summarized into bullet points.

        Returns:
            str: The generated response containing bullet-pointed summaries.

        """
        messages = [
            ("system", system_prompt),
            ("human", text)
        ]
        response = self.generator.generate_response(messages,feature = "COMPARE_DOCUMENT")
        return response
    
        
    