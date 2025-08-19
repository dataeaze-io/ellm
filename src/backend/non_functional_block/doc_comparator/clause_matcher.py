
import pandas as pd
import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import List, Tuple
from rapidfuzz import process, fuzz
import numpy as np
from src.backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document
from src.backend.utils.tracer import trace

class ClauseMatcher:
    def __init__(self,generator,cfg):
        self.generator = generator
        self.prompt = CompareDocPrompts()
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.vector_store = InMemoryVectorStore(self.embeddings)
        self.cfg = cfg
        
    
    def normalize_text(self, text: str) -> str:
        """
        Normalizes the input text, handling potential non-string inputs
        """
        # Convert input to string if it's not already a string
        if not isinstance(text, str):
            text = str(text)
        
        # Convert to lowercase
        text = text.lower()
        # Add space between camel-case words (e.g., "ClosureProcess" -> "Closure Process")
        text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)
        # Remove spaces entirely for cases like "abcd abvdg" and "abcdabvdg" to match
        text = re.sub(r'\s+', '', text)  # Remove all spaces
        return text.strip()
    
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

    
    def normalize_clause(self, clause):
        """
        Converts the clause (string or table data) to a single string and normalizes it.
        Added error handling to prevent 'replace' method issues
        """
        try:
            clause_text = self.get_clause_text(clause)
            normalized_text = self.normalize_text(clause_text)
            return normalized_text
        except Exception as e:
            print(f"Error normalizing clause: {e}")
            return "" 
    
    @trace
    def rapidfuzz_match_clauses(
        self: "ClauseMatcher",
        doc1_data,
        doc2_data):
        """
        Uses RapidFuzz's cdist for batch processing to find matches efficiently,
        with normalization to handle case-insensitive and spacing issues.
        This version adapts to the code1 output format where inputs can be either JSON strings
        or lists of dictionaries (each having 'id', 'clause', and 'header').
       
        Returns:
        - A DataFrame with exact matches.
        - A list of unmatched doc1 clause dictionaries.
        - A list of unmatched doc2 clause dictionaries.
        """
        # If inputs are JSON strings, convert them to lists of dictionaries.
        if isinstance(doc1_data, str):
            doc1_data_clause = json.loads(doc1_data)
        if isinstance(doc2_data, str):
            doc2_data_clause = json.loads(doc2_data)
        
        doc1_data = [item for item in doc1_data_clause if item.get("type") == "clause"]
        doc2_data = [item for item in doc2_data_clause if item.get("type") == "clause"]
        
        non_clause_doc1_data = [item for item in doc1_data_clause if item.get("type") != "clause"]
        non_clause_doc2_data = [item for item in doc2_data_clause if item.get("type") != "clause"]
                
        doc1_clauses = [item["clause"] for item in doc1_data]
        doc2_clauses = [item["clause"] for item in doc2_data]
        doc1_headings = [item["header"] for item in doc1_data]
        clause_ids = [item["id"] for item in doc1_data]
        
        doc1_page_num = [item["page_num"] for item in doc1_data]
        doc1_bounding_boxes = [item["bb_box"] for item in doc1_data]
        doc1_clause_type = [item["type"] for item in doc1_data]
       
        doc2_page_num = [item["page_num"] for item in doc2_data]
        doc2_bounding_boxes = [item["bb_box"] for item in doc2_data]
        doc2_clause_type = [item["type"] for item in doc2_data]
       
        # Normalize text for consistent comparison
        def normalize_clause(clause):
            # Add normalization logic here if needed
            return clause.strip().lower() if isinstance(clause, str) else ""
       
        normalized_doc1_list = [normalize_clause(clause) for clause in doc1_clauses]
        normalized_doc2_list = [normalize_clause(clause) for clause in doc2_clauses]
       
        batch_size = 100
        matches = []
        matched_doc1_indices = set()  # Changed to set for efficient lookups
        matched_doc2_indices = set()  # Changed to set
        matched_headings = []  # Store headings from doc1_data
        matched_clause_ids = []
        
        
        # Process in batches
        for i in range(0, len(normalized_doc1_list), batch_size):
            batch = normalized_doc1_list[i:i + batch_size]
            # Calculate similarity matrix for the current batch
            similarity_matrix = process.cdist(
                queries=batch,
                choices=normalized_doc2_list,
                scorer=fuzz.token_sort_ratio,
                workers=-1
            )
           
            # Create a list of all possible matches with their scores
            all_matches = []
            for batch_idx, scores in enumerate(similarity_matrix):
                doc1_idx = i + batch_idx
                # Only consider clauses that haven't been matched yet
                if doc1_idx not in matched_doc1_indices:
                    for doc2_idx, score in enumerate(scores):
                        # Only consider exact matches (100% similarity)
                        # and only if the doc2 clause hasn't been matched yet
                        if score == 100 and doc2_idx not in matched_doc2_indices:
                            all_matches.append((doc1_idx, doc2_idx, score))
           
            # Sort matches by score (highest first) to prioritize best matches
            all_matches.sort(key=lambda x: x[2], reverse=True)
           
            # Process matches in order of highest score
            for doc1_idx, doc2_idx, score in all_matches:
                # Verify that neither clause has been matched since the sorting
                if doc1_idx not in matched_doc1_indices and doc2_idx not in matched_doc2_indices:
                    matches.append((doc1_clauses[doc1_idx],
                                  doc2_clauses[doc2_idx],
                                  doc1_page_num[doc1_idx],
                                  doc2_page_num[doc2_idx],
                                  doc1_bounding_boxes[doc1_idx],
                                  doc2_bounding_boxes[doc2_idx],
                                  doc1_clause_type[doc1_idx],
                                  doc2_clause_type[doc2_idx]))
                   
                    matched_doc1_indices.add(doc1_idx)
                    matched_doc2_indices.add(doc2_idx)
                   
                    # Append heading from doc1_data (if available) and clause id
                    matched_headings.append(doc1_headings[doc1_idx] if doc1_idx < len(doc1_headings) else None)
                    matched_clause_ids.append(clause_ids[doc1_idx] if doc1_idx < len(clause_ids) else None)
       
        # Get unmatched items (returning the entire dictionary objects)
        unmatched_doc1 = [doc1_data[idx] for idx in range(len(doc1_data))
                        if idx not in matched_doc1_indices]
        unmatched_doc2 = [doc2_data[idx] for idx in range(len(doc2_data))
                            if idx not in matched_doc2_indices]
       
        # Create DataFrame with matches
        df_exact_matching = pd.DataFrame(matches, columns=['doc1', 'doc2', 'doc1_page_num', 'doc2_page_num', 'doc1_bb', 'doc2_bb', 'doc1_clause_type', 'doc2_clause_type'])
        df_exact_matching['Similarity'] = 'SAME'
        df_exact_matching['Difference'] = 'No difference'
        df_exact_matching['highlights'] = df_exact_matching['doc1']
        df_exact_matching['score'] = 100
        df_exact_matching["Bullets"] = "No differences between doc1 text and doc2 text."
        df_exact_matching['clause_id'] = matched_clause_ids
        
        # Add headings column if at least one heading exists
        if any(h is not None for h in matched_headings):
            df_exact_matching['Heading'] = matched_headings 
                
        unmatched_df = self.handle_unmatched_clauses(non_clause_doc1_data,non_clause_doc2_data) 
        final_df = self.concat_exact_match_and_not_clause(df_exact_matching,unmatched_df)    
        return final_df, unmatched_doc1, unmatched_doc2
    
    def handle_unmatched_clauses(
        self: "ClauseMatcher", 
        non_clause_doc1_data, 
        non_clause_doc2_data
    ):
        """
        Process non-clause items from doc1 and doc2 documents.
        
        Args:
        - non_clause_doc1_data: List of non-clause items from doc1 data
        - non_clause_doc2_data: List of non-clause items from doc2 data
        
        Returns:
        - DataFrame with non-clause items, doc1 clauses first, then doc2 clauses
        """
        try:
            # Prepare lists to store non-clause data
            non_clause_data = []
            
            # First, add doc1 non-clause items
            for doc1_non_clause in non_clause_doc1_data:
                non_clause_data.append({
                    'doc1': doc1_non_clause.get('clause', ''),
                    'doc2': '',
                    'doc1_page_num': doc1_non_clause.get('page_num', ''),
                    'doc2_page_num': '',
                    'doc1_bb': doc1_non_clause.get('bb_box', ''),
                    'doc2_bb': '',
                    'doc1_clause_type': doc1_non_clause.get('type', ''),
                    'doc2_clause_type': '',
                    'Similarity': 'Not applicable',
                    'Difference': '',
                    'highlights': '',
                    'score': 0,
                    'Bullets': '',
                    'clause_id': doc1_non_clause.get('id', ''),
                    'Heading': doc1_non_clause.get('header', '')
                })
            
            # Then, add doc2 non-clause items with blank first columns
            for doc2_non_clause in non_clause_doc2_data:
                non_clause_data.append({
                    'doc1': '',
                    'doc2': doc2_non_clause.get('clause', ''),
                    'doc1_page_num': '',
                    'doc2_page_num': doc2_non_clause.get('page_num', ''),
                    'doc1_bb': '',
                    'doc2_bb': doc2_non_clause.get('bb_box', ''),
                    'doc1_clause_type': '',
                    'doc2_clause_type': doc2_non_clause.get('type', ''),
                    'Similarity': 'Not applicable',
                    'Difference': '',
                    'highlights': '',
                    'score': 0,
                    'Bullets': '',
                    'clause_id': doc2_non_clause.get('id', ''),
                    'Heading': doc2_non_clause.get('header', '')
                })
            
            # Create DataFrame from the non-clause data
            df_non_clause = pd.DataFrame(non_clause_data)
            
            return df_non_clause
        except Exception as e:
            print(f"Error in handle_unmatched_clauses: {e}")
        
    def concat_exact_match_and_not_clause(self,df_exact_matching,df_non_clause):
        # Concatenate the exact match and non-clause data
        df_combined = pd.concat([df_exact_matching, df_non_clause], ignore_index=True)
        return df_combined
            
    def model_clause_matcher(self:"ClauseMatcher", doc1_list:list, doc2_list:list) -> List[Tuple[str, str]]:
        """
        Generates a list of tuples containing doc1s and their corresponding doc2 responses.
        
        Args:
            doc1_list (List[str]): List of doc1 strings.
            doc2_list (List[str]): List of doc2 strings.
            system_prompt_similarity (str): System prompt for similarity.
            batch_size (int): Number of items to process in each batch.
        
        Returns:
            List[Tuple[str, str]], List[int]: List of tuples with (doc1, doc2 Response) and matched IDs.
        """        
        clause_text_list = [clause_text for clause_text, clause_id in doc1_list]
        clause_id_list = [clause_id for clause_text, clause_id in doc1_list]
        # Aggregate all doc2 texts into a single dictionary
        batch_size = 2
        doc2_text = {index: value for index, value in enumerate(doc2_list)}

        response_list1 = []
        idx_list = []
        
        for i in range(0, len(clause_text_list), batch_size):
            batch = []
            for k in range(batch_size):
                if i + k < len(clause_text_list):
                    # Correctly pair each doc1_list item with the aggregated doc2_text
                    batch.append((clause_text_list[i + k], doc2_text))

            # Generate responses for the current batch
            response_gen_ = self.gen_response_batch_parallel(self.prompt.system_prompt_similarity, batch)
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
                doc1 = clause_text_list[i + j]
                response_list1.append((doc1, response))
            idx_list.extend(temp_matched_ids)
        matched_in_doc2= [0]*len(response_list1) 
        df = self.doc_get_df(response_list1, matched_in_doc2, clause_id_list)
        return response_list1, idx_list,df
    
    def convert_clauses_to_documents(self, clause_texts: List[str]) -> List[Document]:
        """
        Converts a list of clause texts into Document objects.
        Each clause (which might be a dictionary) is processed to extract only the clause text.
        
        Args:
            clause_texts (List[str]): List of clauses (or clause dictionaries).
        
        Returns:
            List[Document]: List of Document objects with metadata.
        """
        try:
            document_list = []
            
            for index, clause in enumerate(clause_texts, start=1):
                # Use get_clause_text to ensure you extract only the clause text
                clause_text = self.get_clause_text(clause)
                clause_page_num = self.get_clause_page_num(clause)
                clause_bb_box = self.get_clause_bb_box(clause)
                clause_tye = self.get_clause_type(clause)
                
                if clause_text:
                    document = Document(
                        page_content=clause_text,
                        metadata={"clause_id": index,"page_num":clause_page_num,"bb_box":clause_bb_box,"type":clause_tye}
                    )
                    document_list.append(document)
            
            return document_list
        except Exception as e:
            print(f"Error converting clauses to documents: {e}", flush=True)
    
    @trace
    def match_retrieval_clauses(self, doc1_clauses, doc2_clauses: List[str]):
        """
        Matches doc1 clauses with doc2 clauses using vector similarity search.
        Added debug logging to trace data.
        """
        if len(doc1_clauses) > 0:
            print("DEBUG: Sample doc1 clause:", doc1_clauses[0])
        if len(doc2_clauses) > 0:
            print("DEBUG: Sample doc2 clause:", doc2_clauses[0])
            
        # Check for empty input early to avoid later errors.
        if not doc1_clauses or not doc2_clauses:
            empty_df = pd.DataFrame(columns=[
                'doc1', 'doc2', 'Heading', "doc2_page_num", "doc2_bb",
                "doc1_page_num", "doc1_bb", 'doc1_clause_type', 'doc2_clause_type', 'clause_id'
            ])
            return [], [], empty_df

        try:
            documents = self.convert_clauses_to_documents(doc2_clauses)
            self.vector_store.add_documents(documents=documents)

            doc1_clause_ids = [tpl.get("id", None) for tpl in doc1_clauses]
            matched_responses = []
            matched_indices = []

            for idx, tpl in enumerate(doc1_clauses):
                clause_text = tpl.get("clause", "")
                clause_id = tpl.get("id", None)
                doc1_page_num = tpl.get("page_num", None)
                doc1_bb_box = tpl.get("bb_box", None)
                clause_type = tpl.get("type", None)
                clause_heading = tpl.get("header", None)
                clause_text = str(clause_text)
                matched_documents = self.vector_store.similarity_search(clause_text, k=1)

                if matched_documents:
                    best_match = matched_documents[0]
                    matched_responses.append({
                        "doc1": clause_text,
                        "doc2": best_match.page_content,
                        "Heading": clause_heading,
                        "doc2_page_num": best_match.metadata.get("page_num"),
                        "doc2_bb": best_match.metadata.get("bb_box"),
                        "doc1_page_num": doc1_page_num,
                        "doc1_bb": doc1_bb_box,
                        "clause_id": clause_id,
                        "doc1_clause_type": clause_type,
                        "doc2_clause_type": best_match.metadata.get("type")
                    })
                    matched_indices.append(best_match.metadata.get("clause_id"))
                else:
                    print(f"DEBUG: No matching clause found for doc1 clause ID: {clause_id}", flush=True)

            matched_flags = [0] * len(matched_responses)
            response_dataframe = self.doc_get_df(matched_responses, matched_flags, doc1_clause_ids)
            return matched_responses, matched_indices, response_dataframe

        except Exception as e:
            print(f"DEBUG: Error in match_retrieval_clauses: {e}", flush=True)
            return [], [], None
    
    def gen_response_batch_parallel(self:"ClauseMatcher", system_prompt:str, batch_data:List[Tuple[str, str]]) -> List[str]:
        """
        Generates responses in parallel for a batch of data.
        
        Args:
            system_prompt (str): The system prompt for generating responses.
            batch_data (List[Tuple[str, str]]): List of tuples containing (doc1, doc2 Text).
        
        Returns:
            List[str]: List of generated responses.
        """
        with ThreadPoolExecutor() as executor:
            responses = list(
                executor.map(
                    lambda pair: self.gen_response_safe(system_prompt, [pair], max_retries=3),
                    batch_data,
                )
            )
        return responses
    
    def gen_response_safe(self:"ClauseMatcher", system_prompt:str, batch_data, max_retries=3):
        """
        Safely generates a response, retrying upon failure.
        
        Args:
            system_prompt (str): The system prompt for generating responses.
            batch_data (List[Tuple[str, str]]): List of tuples containing (doc1, doc2 Text).
            max_retries (int): Maximum number of retries upon failure.
        
        Returns:
            str: The processed response.
        """
        retries = 0
        while retries < max_retries:
            response_gen = self.gen_response_similarity_batch(system_prompt, batch_data)
            
            if not response_gen:
                retries += 1
                print(f"No responses received. Retrying... ({retries}/{max_retries})")
                if retries == max_retries:
                    print("Max retries reached. Skipping this iteration.")
                    return ""  # Or handle as needed
                continue
            
            response = response_gen[0]  # Extract the first (and only) response
            processed_response = self.process_response(response)
            doc2_idx = self.process_response_id(response)
            if processed_response == "":
                retries += 1
                print(f"Error occurred. Retrying... ({retries}/{max_retries})")
                if retries == max_retries:
                    print("Max retries reached. Skipping this iteration.")
                    return ""  # Or handle as needed
            else:
                return [processed_response, doc2_idx]
        
        return ["", -1]
    
    def gen_response_similarity_batch(self:"ClauseMatcher",system_prompt:str, batch_data:List[Tuple[str, str]]) -> List[str]:
        """
        Generates similarity responses in batch mode.

        Args:
            system_prompt (str): System prompt for the AI model.
            batch_data (List[Tuple[str, str]]): List of tuples containing (draft_text, doc2_text).
        
        Returns:
            List[str]: List of generated responses.
        """
        try:
            results = []
            for draft_text, doc2_text in batch_data:
                messages = [
                    ("system", system_prompt),
                    ("human", f"SENTENCE 1 : {doc2_text} \n\n SENTENCE 2 : {draft_text}"),
                ]
                response = self.generator.generate_response(messages,feature = "COMPARE_DOCUMENT")
                results.append(response)
        
            return results
        except Exception:
            print(f"SENTENCE 1 : {doc2_text} \n\n SENTENCE 2 : {draft_text}" , flush=True )

    def process_response(self:"ClauseMatcher", response:str) -> str:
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
    
    def process_response_id(self:"ClauseMatcher", response:str) -> str:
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
    
    def doc_get_df(self: "ClauseMatcher",matching_list:list, matched_in_doc2:list,clause_id_list: list) -> pd.DataFrame:
        """
        Creates a DataFrame from the matching list and adds page numbers.
        
        Args:
            matching_list (List[Tuple[str, str]]): List of tuples containing (doc1, doc2).
            matched_in_doc2 (List[int]): List of matched indices in doc2.
        
        Returns:
            pd.DataFrame: The constructed DataFrame.
        """
        df = pd.DataFrame(matching_list, columns=['doc1', 'doc2','Heading',"doc2_page_num","doc2_bb","doc1_page_num","doc1_bb",'doc1_clause_type','doc2_clause_type'])
        df['clause_id'] = clause_id_list 
        return df
    
    @trace
    def compute_cdist_scores_rowwise(self:"ClauseMatcher",df:pd.DataFrame) -> pd.DataFrame:
        """
        Computes a row-by-row fuzzy score (doc1 i vs doc2 i)
        using process.cdist, assigning a score of 0 where no match is found
        due to length mismatch.

        :param df: DataFrame with columns 'doc1' and 'doc2'
        :return: The same DataFrame with an added column 'score'
        """
        try:
            # Safety check for None DataFrame
            if df is None or df.empty:
                print("WARNING: DataFrame is None or empty", flush=True)
                return pd.DataFrame()
            
            # Safety check for required columns
            if 'doc1' not in df.columns or 'doc2' not in df.columns:
                print(f"WARNING: Required columns missing from DataFrame. Available: {list(df.columns)}", flush=True)
                df['score'] = 0
                return df
            
            # Convert to string, replacing NaN with "" to avoid errors
            doc1s = [self.normalize_clause(text) for text in df['doc1'].fillna('').tolist()]
            doc2s = [self.normalize_clause(text) for text in df['doc2'].fillna('').tolist()]

            # Full length of the DataFrame
            total_rows = len(df)

            # Determine how many pairs we can actually match (diagonal elements)
            n = min(len(doc1s), len(doc2s))

            # Initialize all scores to 0
            scores = np.zeros(total_rows, dtype=int)

            # If there is overlap, compute cdist on that slice
            if n > 0 and doc1s and doc2s:
                sub_doc1s = doc1s[:n]
                sub_doc2s = doc2s[:n]
                
                # Filter out empty strings
                if any(sub_doc1s) and any(sub_doc2s):
                    # Construct the (n x n) matrix
                    similarity_matrix = process.cdist(
                        queries=sub_doc1s,
                        choices=sub_doc2s,
                        scorer=fuzz.token_sort_ratio,
                        workers=-1
                    )
                    
                    # Safety check for similarity_matrix
                    if similarity_matrix is not None:
                        # The diagonal [i, i] represents the row-wise match
                        diagonal_scores = [similarity_matrix[i][i] for i in range(n)]
                        # Assign those scores to the first n rows
                        scores[:n] = diagonal_scores

            # Add the "score" column to DataFrame
            df['score'] = scores
            mask = df['score'] == 100
            df.loc[mask, 'Difference'] = 'No difference'
            df.loc[mask, 'highlights'] = df.loc[mask,'doc1']
            df.loc[mask, "Bullets"] = "No differences between doc1 text and doc2 text."
            return df
            
        except Exception as e:
            print(f"Error in compute_cdist_scores_rowwise: {e}", flush=True)
            import traceback
            traceback.print_exc()
            # Return a safe DataFrame
            if df is not None:
                df['score'] = 0
                return df
            else:
                return pd.DataFrame()