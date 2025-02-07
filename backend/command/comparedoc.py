from typing import Mapping
from flask import jsonify
from backend.core.command import DZCommand
import time
from backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
import pandas as pd
import json
import re
from concurrent.futures import ThreadPoolExecutor
import os
import logging
from collections import Counter
import multiprocessing
import functools
import base64
import io 
from typing import List, Tuple
from rapidfuzz import process, fuzz
import numpy as np
from backend.core.handler import (
    clause_extractor_handler
)

def time_logger(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time() 
        result = func(*args, **kwargs)
        elapsed_time = time.time()  - start_time
        logging.info(f"Function {func.__name__!r} executed in {elapsed_time:.4f}s")
        return result
    return wrapper


STATUS_MAPPING = {
    "EXACT": "EXACT_MATCHING",
    "EXACT_MATCHING" : "EXACT_MATCHING",
    "SIMILAR": "PARTIAL_MATCHING",
    "PARTIAL_MATCHING": "PARTIAL_MATCHING",
    "PARTIAL": "PARTIAL MATCHING",
    "MISSING": "MISSING",
    "NOT PRESENT": "MISSING",
    "NEW": "NEW",
    "ADDITIONAL": "NEW",
    "DIFFERENT" : "MISSING"
}

class Comparedoc(DZCommand):
    def __init__(self):
        self.prompt = CompareDocPrompts()
        self.num_cores = multiprocessing.cpu_count()
            
    @time_logger  
    def run(self: "Comparedoc",**kwargs: Mapping) -> jsonify:
        """
        Method to get the result of Comparission of the Documents.
        """
        print("in command run..............",flush=True)
        s1 = time.time() 
        self.generator = kwargs["generator"]
        self.upload_cfg=kwargs["upload_cfg"]
        self.cfg  = kwargs["cfg"]
        # self.doc_compare_folder_path =self.upload_cfg['LOCALSTORE']['DOCCOMPARE_FOLDER']
        self.domain = self.cfg["DOMAIN"]
        self.session = kwargs["session"]
        self.text_db = kwargs["text_db"]
        self.audit = kwargs["audit"]
        files = kwargs["files"]
        result_dir = self.upload_cfg['LOCALSTORE']["DOCCOMPARE_FOLDER_RESULT"]
        os.makedirs(result_dir, exist_ok=True)
        # Extract paths using regex
        match = re.match(
            r"Document 1 Path: (.*), Document 2 Path: (.*), doc1_id:(.*),doc2_id:(.*),doc1_name:(.*),doc2_name:(.*)", files
        )     
        if match:
            file1 = match.group(1)  # First capture group
            file2 = match.group(2)  # Second capture group
            doc1_id= match.group(3)
            doc2_id = match.group(4)
            doc1_name = match.group(5)
            doc2_name = match.group(6)
            
            # Print the extracted paths
            print(f"Extracted Document 1 Path: {file1}")
            print(f"Extracted Document 2 Path: {file2}")
        else:
            print("Invalid user_input format. Could not extract document paths.")
        
        doc1_name =  os.path.splitext(doc1_name)[0]
        doc2_name =  os.path.splitext(doc2_name)[0]
        
        RERA_list, RERA_headings = [], []
        Agreement_list, Agreement_headings = [], []
        
        self.audit.audit_access(
                {
                    "document_id": [doc1_id, doc2_id],  # Include both document IDs as a list
                    "subject": f"{doc1_name}, {doc2_name}",  # Include both document names
                },
                use_function_name_as_class_name=False
            )
        
        handler1 = clause_extractor_handler(file1, self.generator, result_dir)
        print("handler...",handler1,flush=True)
        RERA_list, RERA_headings = handler1.extract_clauses()

        handler2 = clause_extractor_handler(file2, self.generator, result_dir)
        Agreement_list, Agreement_headings = handler2.extract_clauses()
    
        batch_size = 2
        start_time = time.time() 
        system_prompt_similarity = self.prompt.system_prompt_similarity
        matched_pairs_rapidfuzz, matched_rera_indices_rapidfuzz, matched_agreement_indices_rapidfuzz, unmatched_rera, unmatched_agreement = self.get_response_list_rapidfuzz_cdist(
            RERA_list=RERA_list,
            Agreement_list=Agreement_list,
            batch_size=100
        )
        df_exact_matching = pd.DataFrame(matched_pairs_rapidfuzz, columns=['Template', 'Agreement'])

        df_exact_matching['Similarity'] = 'exact'
        df_exact_matching['Difference'] = 'No difference'
        df_exact_matching['highlights'] = df_exact_matching['Template']  # Highlight is the template itself
        df_exact_matching['score'] = 100
        df_exact_matching["Bullets"]   ="No differences between Template text and Agreement text."
        # if is_doccx:
        df_exact_matching['Heading'] = [RERA_headings[idx] for idx in matched_rera_indices_rapidfuzz]
        df_exact_matching = df_exact_matching[['Heading', 'Template', 'Agreement', 'Similarity', 'Difference', 'highlights', 'score', 'Bullets']]

        matching_list, matched_ids = self.get_response_list(unmatched_rera,unmatched_agreement,system_prompt_similarity,batch_size)
        s4 = time.time() 
        matched_in_agreement= [0]*len(matching_list)
        
        df = self.doc_get_df(matching_list, matched_in_agreement)
        df = self.add_status(df)
        status_time = time.time()  - s4
        rera_clause_to_heading = {}
        for clause, heading in zip(RERA_list, RERA_headings):
            key = self.make_hashable(clause)
            if key not in rera_clause_to_heading:
                rera_clause_to_heading[key] = heading
                
        agreement_clause_to_heading = {}
        for clause, heading in zip(Agreement_list, Agreement_headings):
            key = self.make_hashable(clause)
            agreement_clause_to_heading[key] = heading
        s5 = time.time() 
        absent_clauses = [
            element
            for i, element in enumerate(unmatched_agreement)
            if (i not in matched_ids or element not in df['Agreement'].tolist())
        ]
        
        absent = [ ("", ele,"Additional","",0) for ele in absent_clauses ]
        df_ab  = pd.DataFrame( absent, columns = ['Template', 'Agreement', 'Similarity','Page Num Template','Page Num Agreement'])
        df = pd.concat([df, df_ab], ignore_index=True)
        additional_time = time.time()  - s5
        s1 = time.time() 
        df1 = self.add_diff_highlight_col(df)
        s2 = time.time() 
        df2 = self.add_bullets(df1) 
        df = self.compute_cdist_scores_rowwise(df2)
        mask = df2['score'] == 100
        df2.loc[mask, 'Difference'] = 'No difference'
        df2.loc[mask, 'highlights'] = df2.loc[mask,'Template']
        df2.loc[mask, "Bullets"] = "No differences between Template text and Agreement text."
        s3 = time.time() 
        final = pd.concat([df2, df_exact_matching], ignore_index=True)
        df2 = final
        df2 = self.process_dataframe(df2,rera_clause_to_heading,agreement_clause_to_heading)        

        s4 = time.time()   
        diff_time = s2 -s1
        heading_time  = s3-s2
        bullets_time = s4 -s3    
        print("Columns before renaming:", df.columns, flush=True)

        rename_dict = {
                 "Heading" : "section_name",
                 "Template":"doc1_clause",
                 "Agreement" : "doc2_clause",
                 "Similarity": "status",
                 "Page Num Template": "doc1_page",
                 "Page Num Agreement": "doc2_page",
                
            }
        
        df12 = df2.rename(columns=rename_dict)   
        print("Columns after renaming:", df12.columns, flush=True)
        
        try:
            excel_base64 = self.generate_excel_base64(df12, doc1_name, doc2_name)
            logging.info("Excel base64 successfully generated.")
        except Exception as e:
            logging.error(f"Failed to generate Excel base64: {e}")
            return jsonify({"status": "FAILURE", "message": "Excel generation failed."}), 500

        
        total_time_elapsed = time.time()  - start_time
        
        print(f"total_time_elapsed : {total_time_elapsed:.2f} seconds ")
        # df = f.run()
        json_result = df12.to_dict(orient='records')
        total_time_elapsed = time.time()  - start_time
        with open("TimeFile.txt", "a") as f:
           
            f.write(f"status_time: {status_time}\n")
            f.write(f"additional_clause_time: {additional_time}\n")
            f.write(f"diff_time : {diff_time}\n")
            f.write(f"heading_time: {heading_time}\n")
            f.write(f"bullets_time: {bullets_time}\n")

        f.close()

        logging.info(f"status_time: {status_time}")
        logging.info(f"additional_clause_time: {additional_time}")
        logging.info(f"diff_time : {diff_time}")
        logging.info(f"heading_time: {heading_time}")
        logging.info(f"bullets_time: {bullets_time}")
        
        structure_response = self.response_structure(json_result,doc1_id,doc2_id,doc1_name,doc2_name,excel_base64=excel_base64 )
        if structure_response.get("status") == "FAILURE":
                return jsonify(structure_response), 400  # Or an appropriate error code

        return jsonify(structure_response), 200 
    
    
    def make_hashable(self:"Comparedoc",item):
        """
        Recursively convert lists and dicts to hashable types.
        - Lists become tuples.
        - Dicts become sorted tuples of (key, value) pairs.
        """
        if isinstance(item, list):
            return tuple(self.make_hashable(x) for x in item)
        elif isinstance(item, dict):
            return tuple(sorted((k, self.make_hashable(v)) for k, v in item.items()))
        else:
            return item
        
    def add_heading_to_df(self:"Comparedoc", df: pd.DataFrame, clause_to_heading: dict, agreement_clause_to_heading: dict) -> pd.DataFrame:
        """
        Adds a 'Heading' column to the given DataFrame by mapping clause and agreement values to headings.

        Parameters:
        - df (pd.DataFrame): The input DataFrame containing 'Template' and 'Agreement' columns.
        - clause_to_heading (dict): A dictionary mapping clause identifiers to their respective headings.
        - agreement_clause_to_heading (dict): A dictionary mapping agreement identifiers to their respective headings.

        Returns:
        - pd.DataFrame: The updated DataFrame with an added 'Heading' column.

        Notes:
        - The function first attempts to retrieve the heading using the 'Agreement' column.
        - If the agreement heading differs from the clause heading, the agreement heading is used.
        - If no valid heading is found, the 'Heading' column is set to None.
        """        
        def get_heading(row):
            # Create keys using a helper (adjust as needed)
            clause_key = self.make_hashable(row['Template'])
            agreement_key = self.make_hashable(row['Agreement'])
            
            # Look up headings from the provided dictionaries
            clause_heading = clause_to_heading.get(clause_key)
            agreement_heading = agreement_clause_to_heading.get(agreement_key)
            
            # Debug output: show the keys and their corresponding headings.
            print(f"Row keys: clause_key={clause_key}, agreement_key={agreement_key}", flush=True)
            print(f"Row headings: clause_heading={clause_heading}, agreement_heading={agreement_heading}", flush=True)
            
            # Decision logic:
            # If agreement heading exists and differs from clause heading, use the agreement heading.
            if agreement_heading is not None and clause_heading != agreement_heading:
                return agreement_heading
            # Otherwise, use the clause heading (could be None if neither exist).
            return clause_heading
        
        # Apply the get_heading function row-wise
        df['Heading'] = df.apply(get_heading, axis=1)
        df.loc[df['Heading'].isna() | (df['Heading'] == ''), 'Heading'] = None
        return df
    
    def process_dataframe(
        self: "Comparedoc", 
        df: pd.DataFrame, 
        clause_to_heading: dict, 
        agreement_clause_to_heading: dict
    ) -> pd.DataFrame:
        """
        Processes a DataFrame by filling missing headings using provided mappings.

        Args:
            self (Comparedoc): Instance of the Comparedoc class.
            df (pd.DataFrame): The DataFrame to process.
            clause_to_heading (dict): A dictionary mapping clauses to headings.
            agreement_clause_to_heading (dict): A dictionary mapping agreement clauses to headings.

        Returns:
            pd.DataFrame: The processed DataFrame with updated headings.
        """
        # Fill missing headings using our mapping (which now calls make_hashable)
        df = self.add_heading_to_df(df, clause_to_heading,agreement_clause_to_heading)
        
        # Print rows that still have missing headings (if any)
        df_without_heading = df[df['Heading'].isna() | (df['Heading'] == '')].copy()
        
        if not df_without_heading.empty:
            df_with_new_headings = self.add_heading(df_without_heading)

            # Merge the newly added headings back into the original dataframe
            df.update(df_with_new_headings)
        return df
    
    @time_logger 
    def doc_get_df(self: "Comparedoc",matching_list:list, matched_in_agreement:list) -> pd.DataFrame:
        """
        Creates a DataFrame from the matching list and adds page numbers.
        
        Args:
            matching_list (List[Tuple[str, str]]): List of tuples containing (Template, Agreement).
            matched_in_agreement (List[int]): List of matched indices in agreement.
        
        Returns:
            pd.DataFrame: The constructed DataFrame.
        """
        df = pd.DataFrame(matching_list, columns=['Template', 'Agreement'])
        return df
        
    @time_logger 
    def process_status(self:"Comparedoc", row:dict) -> str:
        """
        Extracts and processes the "similarity" value from a JSON block inside a given DataFrame row.

        Args:
            row (dict): A dictionary representing a row from a DataFrame. The row must contain a column with an empty string ('') as the key.

        Returns:
            str: The "similarity" value extracted from the JSON block if found; otherwise, an empty string.
        """
        pattern = r"```json(.*?)```" 
        if '' not in row:
            print("Missing column '' in DataFrame row:", row)
            return "" 
        matches = re.findall(pattern, row[''], re.DOTALL)
        try:
            if matches:
                result_dict = json.loads(matches[0])
                return result_dict["similarity"]
            else:
                print(f"No JSON block found in the checklist for element: {matches}")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing JSON for element: {matches[:10]}. Error: {e}")
        except Exception as e:
            print(f"Unexpected error for element: {matches[:10]}. Error: {e}")
        
        return ""
            
    def extract_similarity(self:"Comparedoc",text:str) -> str:
        """
        Extracts the similarity value from the provided text.
        It looks for a pattern like:
        "similarity" : "Exact"  or  "similarity" : Different
        and returns the captured value.
        """
        pattern = r'"similarity"\s*:\s*"?(\w+)"?'
        match = re.search(pattern, text)
        if match:
            return match.group(1)
        return None
    
    @time_logger 
    def get_status_from_model_parallel(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes the DataFrame to add similarity status in parallel.
        
        Args:
            df (pd.DataFrame): The DataFrame containing 'Template' and 'Agreement' columns.
            max_workers (int, optional): The maximum number of worker threads. Defaults to 4.
        
        Returns:
            pd.DataFrame: The DataFrame with the 'Similarity' column added.
        """
        def process_row(row):
            template_text = row['Template']
            agreement_text = row['Agreement']
            result_text = self.Gen_status(self.prompt.system_prompt_status, template_text, agreement_text)
            sim_value = self.extract_similarity(result_text)
            return sim_value

        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        df["Similarity"] = differences
        df.loc[df["Similarity"].str.lower() == "different", "Agreement"] = ""
        return df

    @time_logger 
    def get_diff_from_model_parallel(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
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
        def process_row(row):
            template_text = row['Template']
            agreement_text = row['Agreement']
            similarity = (row.get('Similarity') or "").strip().lower()
            print(f"Diff - Row similarity: {similarity}", flush=True)  # Debug print

            # similarity = row['Similarity']
            # if len(agreement_text) == 0 or similarity != "similar":
            if not agreement_text or similarity != "similar":
                return ""
            return self.Gen_response_diff( self.prompt.system_prompt_diff, template_text, agreement_text)
        
        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        df['Difference'] = differences
        return df

    @time_logger 
    def Gen_response_highlights(self:"Comparedoc",system_prompt:str,template_text:str, agreement_text:str) -> str:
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
        response = self.generator.generate_response(messages)
        return  response

    @time_logger 
    def get_highlight_from_model_parallel(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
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
            if not agreement_text or similarity != "similar":
                return ""
            return self.Gen_response_highlights(self.prompt.system_prompt_highlight,template_text, agreement_text)
    
        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        df['highlights'] = differences
        return df
    
    @time_logger 
    def Gen_heading(self:"Comparedoc",system_prompt:str,text:str) -> str:
        """
        Generates a heading based on the given system prompt and input text.
        
        Args:
            system_prompt (str): The system-generated prompt for heading generation.
            text (str): The input text for heading extraction.
        
        Returns:
            str: The generated heading.
        """
        try:
            messages=[
                        ("system",  system_prompt ),
                        ("human",  text )
                ]
            response = self.generator.generate_response(messages)
            return  response
        except Exception as e:
            print(f"Gen_heading exception: {text}, Error: {e}", flush=True)

    @time_logger 
    def get_heading_from_model_parallel(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes a DataFrame in parallel to generate headings for each row.
        
        Args:
            df (DataFrame): Input DataFrame containing 'Template' and 'Agreement' columns.
        
        Returns:
            DataFrame: Updated DataFrame with a new column 'Heading'.
        """
        def process_row(row):
            text = row['Template'] 
            if row["Similarity"] == "Additional":
                text = row['Agreement'] 
            return  self.Gen_heading(self.prompt.system_prompt_heading,text)

        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        
        df['Heading'] = differences
        return df
    
    @time_logger 
    def get_bullets_from_model_parallel(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
        """
        Processes a DataFrame in parallel to extract bullet points from differences.
        
        Args:
            df (DataFrame): Input DataFrame containing 'Difference' column.
        
        Returns:
            DataFrame: Updated DataFrame with a new column 'Bullets'.
        """
        def process_row(row):
            text = row['Difference']
            if not text:
            # if len(text) ==0 :
                return ""
            return self.Gen_bullets(self.prompt.system_prompt_bullets,text)
        with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
            differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))
        df['Bullets'] = differences
        return df

    @time_logger 
    def process_heading(self:"Comparedoc", row) -> str:
        """
        Extracts the heading from a JSON block in the 'Heading' column.
        
        Args:
            row (Series): A row from the DataFrame containing the 'Heading' field.
        
        Returns:
            str: Extracted heading if found, otherwise an empty string.
        """
        pattern = r"```json(.*?)```" 
        matches = re.findall(pattern, row['Heading'], re.DOTALL)
        try:
            if matches:
                result_dict = json.loads(matches[0])
                return result_dict["Heading"]
            else:
                print(f"No JSON block found in the checklist for element: {matches}")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing JSON for element: {matches[:10]}. Error: {e}")
        except Exception as e:
            print(f"Unexpected error for element: {matches[:10]}. Error: {e}")
        
        return ""

    @time_logger 
    def add_status(self:"Comparedoc",df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds a status column to the DataFrame by processing it in parallel.
        
        Args:
            df (DataFrame): The input DataFrame.
        
        Returns:
            DataFrame: Updated DataFrame with status information.
        """
        df = self.get_status_from_model_parallel(df)
        return df

    @time_logger 
    def add_diff_highlight_col(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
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

    @time_logger 
    def add_heading(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds headings to the given DataFrame.

        Args:
            df (pd.DataFrame): Input DataFrame containing document text.
        
        Returns:
            pd.DataFrame: DataFrame with extracted headings.
        """
        df = self.get_heading_from_model_parallel( df)
        df['Heading'] = df.apply(self.process_heading, axis=1)
        return df

    @time_logger 
    def add_bullets(self:"Comparedoc", df:pd.DataFrame) -> pd.DataFrame:
        """
        Adds bullet points to the given DataFrame.

        Args:
            df (pd.DataFrame): Input DataFrame containing differences.
        
        Returns:
            pd.DataFrame: DataFrame with extracted bullet points.
        """
        df = self.get_bullets_from_model_parallel( df)
        return df
    
    @time_logger 	    
    def process_agreement_rem(self:"Comparedoc",
                              matched_in_agreement: List[int], 
                             Agreement_list: List[str], 
                             page_idx_agreement: List[int]) -> List[Tuple[str, str, str, str, int]]:
        """
        Processes the agreement list to identify and return absent items.

        Args:
            matched_in_agreement (list): List of indices that are matched in the agreement.
            Agreement_list (list): List of agreement items.
            page_idx_agreement (list): List of page indices corresponding to the agreement items.

        Returns:
            list: List of tuples representing absent items in the format 
                  ("", Agreement_list[i], "Additional", "", page_idx_agreement[i]).
        """
        matched = set(matched_in_agreement)
        absent = []
        for i in range(len(Agreement_list)):
            if i not in matched:
                absent.append(("",Agreement_list[i],"Additional","",page_idx_agreement[i]))
        return absent

    @time_logger 
    def process_response(self:"Comparedoc", response:str) -> str:
        """
        Processes the response to extract the relevant JSON content.
        
        Args:
            response (str): The raw response string.
        
        Returns:
            str: The extracted "Most Similar" value or an empty string if extraction fails.
        """
        if not isinstance(response, str):
            print(f"Invalid response type: {type(response)}. Expected a string.")
            return ""
        
        pattern = r"```json(.*?)```" 
        matches = re.findall(pattern, response, re.DOTALL)
        try:
            if matches:
                result_dict = json.loads(matches[0])
                return result_dict.get("Most Similar", "")
            else:
                print(f"No JSON block found in the response: {response}")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing JSON for response: {response[:10]}. Error: {e}")
        except Exception as e:
            print(f"Unexpected error for response: {response[:10]}. Error: {e}")
        
        return ""
    
    @time_logger 
    def process_response_id(self:"Comparedoc", response:str) -> str:
        """
        Processes the response to extract the relevant JSON content.
        
        Args:
            response (str): The raw response string.
        
        Returns:
            str: The extracted "Most Similar" value or an empty string if extraction fails.
        """
        if not isinstance(response, str):
            print(f"Invalid response type: {type(response)}. Expected a string.")
            return ""
        
        pattern = r"```json(.*?)```" 
        matches = re.findall(pattern, response, re.DOTALL)
        try:
            if matches:
                result_dict = json.loads(matches[0])
                return result_dict.get("Index", "")
            else:
                print(f"No JSON block found in the response: {response}")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing JSON for response: {response[:10]}. Error: {e}")
        except Exception as e:
            print(f"Unexpected error for response: {response[:10]}. Error: {e}")
        
        return ""

    def normalize_text(self:"Comparedoc",text: str) -> str:
        """
        Normalizes the input text by:
        1. Converting to lowercase for case-insensitive matching.
        2. Replacing multiple spaces or missing spaces with a single space.
        3. Ensuring consistency for cases like "abcd abvdg" and "abcdabvdg".
        """
        # Convert to lowercase
        text = text.lower()
        # Add space between camel-case words (e.g., "ClosureProcess" -> "Closure Process")
        text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)
        # Remove spaces entirely for cases like "abcd abvdg" and "abcdabvdg" to match
        text = re.sub(r'\s+', '', text)  # Remove all spaces
        return text.strip()
    
    def get_clause_text(self:"Comparedoc",clause:str) -> str:
        """
        Converts a clause into a single string.
        - If the clause is already a string, returns it.
        - If the clause is a list (such as table content represented as a list of rows),
        it flattens the rows into one string.
        """
        if isinstance(clause, str):
            return clause
        elif isinstance(clause, list):
            flattened = []
            for item in clause:
                if isinstance(item, list):
                    # Join the row (list of cell texts) into a single string.
                    flattened.append(" ".join(map(str, item)))
                else:
                    flattened.append(str(item))
            # Join all rows/items with a space.
            return " ".join(flattened)
        else:
            return str(clause)
    
    def normalize_clause(self:"Comparedoc",clause:str) -> str:
        """
        Converts the clause (string or table data) to a single string and normalizes it.
        """
        clause_text = self.get_clause_text(clause)
        normalize_text = self.normalize_text(clause_text)
        return normalize_text

    def get_response_list_rapidfuzz_cdist(
            self:"Comparedoc",
            RERA_list: List[str],
            Agreement_list: List[str],
            batch_size: int = 100
        ) -> Tuple[List[Tuple[str, str]], List[int], List[int], List[str], List[str]]:
            """
            Uses RapidFuzz's cdist for batch processing to find matches efficiently,
            with normalization to handle case-insensitive and spacing issues.
            """
            # Normalize text for consistent comparison
            normalized_rera_list = [self.normalize_clause(rera) for rera in RERA_list]
            normalized_agreement_list = [self.normalize_clause(agreement) for agreement in Agreement_list]

            matches = []
            matched_rera_indices = []
            matched_agreement_indices = []
            matched_agreement_set = set()
            
            # Process in batches
            for i in range(0, len(normalized_rera_list), batch_size):
                batch = normalized_rera_list[i:i + batch_size]
                # Calculate similarity matrix for current batch
                similarity_matrix = process.cdist(
                    queries=batch,
                    choices=normalized_agreement_list,
                    scorer=fuzz.token_sort_ratio,
                    workers=-1
                )
                
                # Find best matches for current batch
                for batch_idx, scores in enumerate(similarity_matrix):
                    rera_idx = i + batch_idx
                    best_match_idx = np.argmax(scores)
                    best_match_score = scores[best_match_idx]
                    similarity_threshold = 95  # Adjust threshold to handle partial matches
                    if best_match_score >= similarity_threshold:
                        # Append the original strings, not normalized ones
                        matches.append((RERA_list[rera_idx], Agreement_list[best_match_idx]))
                        matched_rera_indices.append(rera_idx)
                        matched_agreement_indices.append(best_match_idx)
                        matched_agreement_set.add(best_match_idx)
            
            # Get unmatched items
            unmatched_rera = [
                rera for idx, rera in enumerate(RERA_list)
                if idx not in matched_rera_indices
            ]
            unmatched_agreement = [
                agreement for idx, agreement in enumerate(Agreement_list)
                if idx not in matched_agreement_set
            ] 
            return matches, matched_rera_indices, matched_agreement_indices, unmatched_rera, unmatched_agreement

    @time_logger 
    def Gen_response_similarity_batch(self:"Comparedoc",system_prompt:str, batch_data:List[Tuple[str, str]]) -> List[str]:
        """
        Generates similarity responses in batch mode.

        Args:
            system_prompt (str): System prompt for the AI model.
            batch_data (List[Tuple[str, str]]): List of tuples containing (draft_text, agreement_text).
        
        Returns:
            List[str]: List of generated responses.
        """
        try:
            results = []
            for draft_text, agreement_text in batch_data:
                messages = [
                    ("system", system_prompt),
                    ("human", f"SENTENCE 1 : {agreement_text} \n\n SENTENCE 2 : {draft_text}"),
                ]
                response = self.generator.generate_response(messages)
                results.append(response)
        
            return results
        except Exception:
            print(f"SENTENCE 1 : {agreement_text} \n\n SENTENCE 2 : {draft_text}" , flush=True )
    
    @time_logger 
    def Gen_response_batch_parallel(self:"Comparedoc", system_prompt:str, batch_data:List[Tuple[str, str]]) -> List[str]:
        """
        Generates responses in parallel for a batch of data.
        
        Args:
            system_prompt (str): The system prompt for generating responses.
            batch_data (List[Tuple[str, str]]): List of tuples containing (Template, Agreement Text).
        
        Returns:
            List[str]: List of generated responses.
        """
        with ThreadPoolExecutor() as executor:
            responses = list(
                executor.map(
                    lambda pair: self.Gen_response_safe(system_prompt, [pair], max_retries=3),
                    batch_data,
                )
            )
        return responses

    @time_logger 
    def process_response_closest(self:"Comparedoc", response:str) -> str:
        """
        Extracts the closest match from a JSON response.

        Args:
            response (str): Response text containing JSON data.
        
        Returns:
            Union[str, int]: Closest match string or -1 if extraction fails.
        """
        pattern = r"```json(.*?)```" 
        matches = re.findall(pattern, response, re.DOTALL)
        try:
            if matches:
                result_dict = json.loads(matches[0])
                return result_dict["closest"]
            else:
                print(f"No JSON block found in the checklist for element: {response}")
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error parsing JSON for element: {response[:10]}. Error: {e}")
        except Exception as e:
            print(f"Unexpected error for element: {response[:10]}. Error: {e}")
        
        return -1
    
    @time_logger 
    def Gen_response_safe(self:"Comparedoc", system_prompt:str, batch_data, max_retries=3):
        """
        Safely generates a response, retrying upon failure.
        
        Args:
            system_prompt (str): The system prompt for generating responses.
            batch_data (List[Tuple[str, str]]): List of tuples containing (Template, Agreement Text).
            max_retries (int): Maximum number of retries upon failure.
        
        Returns:
            str: The processed response.
        """
        retries = 0
        while retries < max_retries:
            response_gen = self.Gen_response_similarity_batch(system_prompt, batch_data)
            
            if not response_gen:
                retries += 1
                print(f"No responses received. Retrying... ({retries}/{max_retries})")
                if retries == max_retries:
                    print("Max retries reached. Skipping this iteration.")
                    return ""  # Or handle as needed
                continue
            
            response = response_gen[0]  # Extract the first (and only) response
            processed_response = self.process_response(response)
            agreement_idx = self.process_response_id(response)
            if processed_response == "":
                retries += 1
                print(f"Error occurred. Retrying... ({retries}/{max_retries})")
                if retries == max_retries:
                    print("Max retries reached. Skipping this iteration.")
                    return ""  # Or handle as needed
            else:
                return [processed_response, agreement_idx]
        
        return ["", -1]

    @time_logger 
    def get_response_list(self:"Comparedoc", RERA_list:list, Agreement_list:list, system_prompt_similarity:str, batch_size) -> List[Tuple[str, str]]:
        """
        Generates a list of tuples containing templates and their corresponding agreement responses.
        
        Args:
            RERA_list (List[str]): List of template strings.
            Agreement_list (List[str]): List of agreement strings.
            system_prompt_similarity (str): System prompt for similarity.
            batch_size (int): Number of items to process in each batch.
        
        Returns:
            List[Tuple[str, str]], List[int]: List of tuples with (Template, Agreement Response) and matched IDs.
        """
        # Aggregate all agreement texts into a single dictionary
        agreement_text = {index: value for index, value in enumerate(Agreement_list)}

        response_list1 = []
        idx_list = []
        for i in range(0, len(RERA_list), batch_size):
            batch = []
            for k in range(batch_size):
                if i + k < len(RERA_list):
                    # Correctly pair each RERA_list item with the aggregated agreement_text
                    batch.append((RERA_list[i + k], agreement_text))

            # Generate responses for the current batch
            response_gen_ = self.Gen_response_batch_parallel(system_prompt_similarity, batch)
            print("response_gen_ (raw):", response_gen_, flush=True)

            # Initialize temporary lists
            temp_responses = []
            temp_matched_ids = []

            for idx, sublist in enumerate(response_gen_):
                if isinstance(sublist, (list, tuple)) and len(sublist) >= 2:
                    response, matched_id = sublist[0], sublist[1]
                    # Handle responses starting with "NONE"
                    response = "" if isinstance(response, str) and response.startswith("NONE") else response
                    temp_responses.append(response)
                    temp_matched_ids.append(matched_id)
                else:
                    print(f"Invalid sublist at batch index {i + idx}: {sublist}", flush=True)
                    # Append default values or handle as needed
                    temp_responses.append("")
                    temp_matched_ids.append(None)

            # Append valid responses to the main list
            for j, response in enumerate(temp_responses):
                template = RERA_list[i + j]
                response_list1.append((template, response))
            idx_list.extend(temp_matched_ids)

        print("response_list1...", response_list1, flush=True)
        return response_list1, idx_list

    @time_logger 
    def Gen_status(self:"Comparedoc", system_prompt:str, template_text:str, agreement_text:str) -> str:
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
        messages = [
            ("system", system_prompt),
            ("human", f"SENTENCE 1 : {template_text} \n\n SENTENCE 2 : {agreement_text}"),
        ]
        response = self.generator.generate_response(messages)
        log_file="output_log.txt"
        # Prepare log entry
        log_entry = (
            f"\nSENTENCE 1: {template_text}\n"
            f"SENTENCE 2: {agreement_text}\n"
            f"Generated Response: {response}\n"
            f"{'-'*50}\n"
        )
        
        # Append to file
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(log_entry)

        return response

    @time_logger 
    def Gen_response_diff(self:"Comparedoc", system_prompt:str, template_text:str, agreement_text:str) -> str:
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
            ("system", system_prompt),
            ("human", f"SENTENCE 1 : {template_text} \n\n SENTENCE 2 : {agreement_text}"),
        ]
        response = self.generator.generate_response(messages)
        return response
    
    @time_logger  
    def Gen_bullets(self:"Comparedoc", system_prompt, text):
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
        response = self.generator.generate_response(messages)
        return response
    
    def generate_excel_base64(self:"Comparedoc", df12: pd.DataFrame, doc1_name: str, doc2_name: str) -> str:
        """
        Generates a base64-encoded Excel file from the provided DataFrame with standardized status mappings.
        Applies merged cells for the same `section_name`, moves `section_name` to the first column,
        and adds document names as separate rows before headers.

        Args:
            df12 (pd.DataFrame): The DataFrame containing the comparison results.
            doc1_name (str): Name of Document 1.
            doc2_name (str): Name of Document 2.

        Returns:
            str: Base64-encoded string of the Excel file.
        """
        try:
            # Apply STATUS_MAPPING to the 'status' column
            df12['status'] = df12['status'].apply(self.map_status)

            # Rename columns for Excel
            excel_columns = {
                'doc1_clause': f'{doc1_name}',
                'doc2_clause': f'{doc2_name}',
                'doc1_page': f'{doc1_name} Page No',
                'doc2_page': f'{doc2_name} Page No',
                'status': 'Status',
                'section_name': 'Section Name',
                'Difference': 'Difference',
                'bullets': 'Bullets',
                'score': 'Score'
            }
            df_excel = df12.rename(columns=excel_columns)

            # Move 'Section Name' to the first column
            cols = ['Section Name'] + [col for col in df_excel.columns if col != 'Section Name']
            df_excel = df_excel[cols]

            # Sort DataFrame by 'Section Name' for proper merging
            df_excel.sort_values(by='Section Name', inplace=True)

            logging.debug(f"Columns in df_excel after renaming and reordering: {df_excel.columns.tolist()}")

            # Export DataFrame to Excel with merged cells and extra header rows
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
                df_excel.to_excel(writer, index=False, startrow=2, sheet_name='Comparison')  # Start at row 2 to add extra rows

                # Get workbook and worksheet objects
                workbook = writer.book
                worksheet = writer.sheets['Comparison']

                # Define formatting
                merge_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'bold': True, 'border': 1})
                doc_format = workbook.add_format({'bold': True, 'font_size': 12})

                # Add document names as additional rows before headers
                worksheet.write(0, 0, f'Document 1: {doc1_name}', doc_format)
                worksheet.write(1, 0, f'Document 2: {doc2_name}', doc_format)

                # Identify sections to merge
                section_column_index = df_excel.columns.get_loc('Section Name')  # Get column index
                row_start = 3  # Adjusted for additional rows before headers
                prev_section = None

                for row in range(len(df_excel)):
                    current_section = df_excel.iloc[row]['Section Name']

                    if current_section == prev_section:
                        continue  # Skip since it's already covered by merge
                    else:
                        # Find how many rows this section spans
                        section_rows = df_excel[df_excel['Section Name'] == current_section].shape[0]

                        if section_rows > 1:
                            worksheet.merge_range(row_start, section_column_index, row_start + section_rows - 1,
                                                section_column_index, current_section, merge_format)

                        row_start += section_rows
                        prev_section = current_section

            # Encode Excel file to base64
            excel_base64 = base64.b64encode(excel_buffer.getvalue()).decode('utf-8')
            logging.info("Excel file successfully encoded to base64.")
            return excel_base64

        except Exception as e:
            logging.error(f"Error in generate_excel_base64: {e}")
            raise e
    
    def map_status(self:"Comparedoc", status: str) -> str:
        """
        Maps the raw status to the standardized status using STATUS_MAPPING.

        Args:
            status (str): The raw status string.

        Returns:
            str: The standardized status string.
        """
        if isinstance(status, str):
            return STATUS_MAPPING.get(status.upper(), "UNKNOWN")
        return "UNKNOWN"
    
    def compute_cdist_scores_rowwise(self:"Comparedoc",df:pd.DataFrame) -> pd.DataFrame:
        """
        Computes a row-by-row fuzzy score (Template i vs Agreement i)
        using process.cdist, assigning a score of 0 where no match is found
        due to length mismatch.

        :param df: DataFrame with columns 'Template' and 'Agreement'
        :return: The same DataFrame with an added column 'score'
        """
        # Convert to string, replacing NaN with "" to avoid errors
        templates = df['Template'].fillna('').tolist()
        agreements = df['Agreement'].fillna('').tolist()
        
        templates = [self.normalize_clause(text) for text in templates]
        agreements = [self.normalize_clause(text) for text in agreements]

        # Full length of the DataFrame
        total_rows = len(df)

        # Determine how many pairs we can actually match (diagonal elements)
        n = min(len(templates), len(agreements))

        # Initialize all scores to 0
        scores = np.zeros(total_rows, dtype=int)

        # If there is overlap, compute cdist on that slice
        if n > 0:
            sub_templates = templates[:n]
            sub_agreements = agreements[:n]

            # Construct the (n x n) matrix
            similarity_matrix = process.cdist(
                queries=sub_templates,
                choices=sub_agreements,
                scorer=fuzz.token_sort_ratio,
                workers=-1
            )

            # The diagonal [i, i] represents the row-wise match
            diagonal_scores = [similarity_matrix[i, i] for i in range(n)]

            # Assign those scores to the first n rows
            scores[:n] = diagonal_scores

        # Add the "score" column to DataFrame
        df['score'] = scores
        return df
    
    @time_logger 
    def response_structure(self:"Comparedoc", result:list, doc1_id:str, doc2_id:str, doc1_name:str, doc2_name:str,excel_base64:dict) -> dict:
        """
        Constructs a structured response for document comparison results.

        Args:
            result (list): A list of dictionaries containing comparison details between two documents.
            doc1_id (str): The unique identifier for the first document.
            doc2_id (str): The unique identifier for the second document.
            doc1_name (str): The name of the first document.
            doc2_name (str): The name of the second document.
            excel_base64 (str): The base64-encoded string representation of the Excel file containing comparison results.

        Returns:
            dict: A dictionary containing structured comparison results, including:
                - `status` (str): Status of the comparison (always "SUCCESS").
                - `content` (dict): Contains document details and comparison data:
                    - `doc_1_id` (str): ID of the first document.
                    - `doc_2_id` (str): ID of the second document.
                    - `doc_1_name` (str): Name of the first document.
                    - `doc_2_name` (str): Name of the second document.
                    - `total_status_counts` (dict): Count of occurrences for each comparison status (e.g., EXACT_MATCHING, PARTIAL_MATCHING, etc.).
                    - `comparison_result_sections` (list): A list of sections with clause-level comparison details.
                    - `excel_file` (str): Base64-encoded Excel file data.
                - `content_type` (str): Specifies the UI component type ("DzCompareUiComponent").

        Raises:
            ValueError: If page numbers are missing from the comparison result.

        """
        sections_dict = {}
        total_status_counter = Counter() 
        print("result from...........",result,flush=True)
        for i, item in enumerate(result):
            doc1_page = item.get("doc1_page")
            doc2_page = item.get("doc2_page")
            
            # Validate page numbers
            if doc1_page is None or doc2_page is None:
                raise ValueError("Page numbers are missing in the comparison result.")

            doc1_url = f"{self.domain}/pdf/{doc1_id}#page={doc1_page}"
            doc2_url = f"{self.domain}/pdf/{doc2_id}#page={doc2_page}"
            
            section_name = item.get("section_name", f"section{i+1}")

            # Initialize the section in sections_dict if not already present
            if section_name not in sections_dict:
                sections_dict[section_name] = {
                    "section_name": section_name,
                    "clauses": [],
                    "EXACT_MATCHING": 0,
                    "PARTIAL_MATCHING": 0,
                    "MISSING": 0,
                    "NEW": 0
                }
            
            raw_status = item.get("status", "").upper()
            mapped_status = STATUS_MAPPING.get(raw_status, "UNKNOWN")
            
            if mapped_status in ["EXACT_MATCHING"]:
                sections_dict[section_name]["EXACT_MATCHING"] += 1
            elif mapped_status == "PARTIAL_MATCHING":
                sections_dict[section_name]["PARTIAL_MATCHING"] += 1
            elif mapped_status == "MISSING":
                sections_dict[section_name]["MISSING"] += 1
            elif mapped_status == "NEW":
                sections_dict[section_name]["NEW"] += 1
            else:
                logging.warning(f"Unknown status '{raw_status}' encountered. Assigned to 'UNKNOWN'.")
                
            total_status_counter[mapped_status] += 1

            clause_dict = {
                "Id": str(i),
                "doc1_clause": item.get("doc1_clause", ""),
                "doc1_page": str(doc1_page),
                "doc1_url": doc1_url,
                "doc2_clause": item.get("doc2_clause", ""),
                "doc2_page": str(doc2_page),
                "doc2_url": doc2_url,
                "status": mapped_status,
                "bullets": item.get("Bullets",""),
                "score" : item.get("score","")
            }
            sections_dict[section_name]["clauses"].append(clause_dict)
        comparison_result_sections = list(sections_dict.values())
        total_status_counts = {
            "EXACT_MATCHING": total_status_counter.get("EXACT_MATCHING", 0),
            "PARTIAL_MATCHING": total_status_counter.get("PARTIAL_MATCHING", 0),
            "MISSING": total_status_counter.get("MISSING", 0),
            "NEW": total_status_counter.get("NEW", 0),
            "UNKNOWN": total_status_counter.get("UNKNOWN", 0)
            }
        
        
        output_response = {
                "status": "SUCCESS",
                "content": {
                    "doc_1_id": doc1_id,
                    "doc_2_id": doc2_id,
                    "doc_1_name": doc1_name,
                    "doc_2_name": doc2_name,
                    "total_status_counts": total_status_counts, 
                    "comparison_result_sections": comparison_result_sections,
                    "excel_file": excel_base64 
                },
                "content_type": "DzCompareUiComponent"
            }
        return output_response

