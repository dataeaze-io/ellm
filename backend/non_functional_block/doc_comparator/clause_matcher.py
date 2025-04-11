
import pandas as pd
import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import List, Tuple
from rapidfuzz import process, fuzz
import numpy as np
from backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document
from typing import Tuple, List, Dict
from sentence_transformers import SentenceTransformer
import scipy.spatial
import traceback
import time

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
    
    def rapidfuzz_match_clauses(
        self: "ClauseMatcher",
        RERA_data,
        Agreement_data):
        """
        Uses RapidFuzz's cdist for batch processing to find matches efficiently,
        with normalization to handle case-insensitive and spacing issues.
        This version adapts to the code1 output format where inputs can be either JSON strings
        or lists of dictionaries (each having 'id', 'clause', and 'header').
       
        Returns:
        - A DataFrame with exact matches.
        - A list of unmatched RERA clause dictionaries.
        - A list of unmatched Agreement clause dictionaries.
        """
        # If inputs are JSON strings, convert them to lists of dictionaries.
        if isinstance(RERA_data, str):
            RERA_data_clause = json.loads(RERA_data)
        if isinstance(Agreement_data, str):
            Agreement_data_clause = json.loads(Agreement_data)
        
        RERA_data = [item for item in RERA_data_clause if item.get("type") == "clause"]
        Agreement_data = [item for item in Agreement_data_clause if item.get("type") == "clause"]
        
        non_clause_RERA_data = [item for item in RERA_data_clause if item.get("type") != "clause"]
        non_clause_Agreement_data = [item for item in Agreement_data_clause if item.get("type") != "clause"]
                
        RERA_clauses = [item["clause"] for item in RERA_data]
        Agreement_clauses = [item["clause"] for item in Agreement_data]
        RERA_headings = [item["header"] for item in RERA_data]
        clause_ids = [item["id"] for item in RERA_data]
        
        rera_page_num = [item["page_num"] for item in RERA_data]
        rera_bounding_boxes = [item["bb_box"] for item in RERA_data]
        rera_clause_type = [item["type"] for item in RERA_data]
       
        agreement_page_num = [item["page_num"] for item in Agreement_data]
        agreement_bounding_boxes = [item["bb_box"] for item in Agreement_data]
        agreement_clause_type = [item["type"] for item in Agreement_data]
       
        # Normalize text for consistent comparison
        def normalize_clause(clause):
            # Add normalization logic here if needed
            return clause.strip().lower() if isinstance(clause, str) else ""
       
        normalized_rera_list = [normalize_clause(clause) for clause in RERA_clauses]
        normalized_agreement_list = [normalize_clause(clause) for clause in Agreement_clauses]
       
        batch_size = 100
        matches = []
        matched_rera_indices = set()  # Changed to set for efficient lookups
        matched_agreement_indices = set()  # Changed to set
        matched_headings = []  # Store headings from RERA_data
        matched_clause_ids = []
        
        
        # Process in batches
        for i in range(0, len(normalized_rera_list), batch_size):
            batch = normalized_rera_list[i:i + batch_size]
            # Calculate similarity matrix for the current batch
            similarity_matrix = process.cdist(
                queries=batch,
                choices=normalized_agreement_list,
                scorer=fuzz.token_sort_ratio,
                workers=-1
            )
           
            # Create a list of all possible matches with their scores
            all_matches = []
            for batch_idx, scores in enumerate(similarity_matrix):
                rera_idx = i + batch_idx
                # Only consider clauses that haven't been matched yet
                if rera_idx not in matched_rera_indices:
                    for agreement_idx, score in enumerate(scores):
                        # Only consider exact matches (100% similarity)
                        # and only if the agreement clause hasn't been matched yet
                        if score == 100 and agreement_idx not in matched_agreement_indices:
                            all_matches.append((rera_idx, agreement_idx, score))
           
            # Sort matches by score (highest first) to prioritize best matches
            all_matches.sort(key=lambda x: x[2], reverse=True)
           
            # Process matches in order of highest score
            for rera_idx, agreement_idx, score in all_matches:
                # Verify that neither clause has been matched since the sorting
                if rera_idx not in matched_rera_indices and agreement_idx not in matched_agreement_indices:
                    matches.append((RERA_clauses[rera_idx],
                                  Agreement_clauses[agreement_idx],
                                  rera_page_num[rera_idx],
                                  agreement_page_num[agreement_idx],
                                  rera_bounding_boxes[rera_idx],
                                  agreement_bounding_boxes[agreement_idx],
                                  rera_clause_type[rera_idx],
                                  agreement_clause_type[agreement_idx]))
                   
                    matched_rera_indices.add(rera_idx)
                    matched_agreement_indices.add(agreement_idx)
                   
                    # Append heading from RERA_data (if available) and clause id
                    matched_headings.append(RERA_headings[rera_idx] if rera_idx < len(RERA_headings) else None)
                    matched_clause_ids.append(clause_ids[rera_idx] if rera_idx < len(clause_ids) else None)
       
        # Get unmatched items (returning the entire dictionary objects)
        unmatched_rera = [RERA_data[idx] for idx in range(len(RERA_data))
                        if idx not in matched_rera_indices]
        unmatched_agreement = [Agreement_data[idx] for idx in range(len(Agreement_data))
                            if idx not in matched_agreement_indices]
       
        # Create DataFrame with matches
        df_exact_matching = pd.DataFrame(matches, columns=['Template', 'Agreement', 'doc1_page_num', 'doc2_page_num', 'doc1_bb', 'doc2_bb', 'doc1_clause_type', 'doc2_clause_type'])
        df_exact_matching['Similarity'] = 'SAME'
        df_exact_matching['Difference'] = 'No difference'
        df_exact_matching['highlights'] = df_exact_matching['Template']
        df_exact_matching['score'] = 100
        df_exact_matching["Bullets"] = "No differences between Template text and Agreement text."
        df_exact_matching['clause_id'] = matched_clause_ids
        
        # Add headings column if at least one heading exists
        if any(h is not None for h in matched_headings):
            df_exact_matching['Heading'] = matched_headings 
                
        unmatched_df = self.handle_unmatched_clauses(non_clause_RERA_data,non_clause_Agreement_data) 
        final_df = self.concat_exact_match_and_not_clause(df_exact_matching,unmatched_df)    
        return final_df, unmatched_rera, unmatched_agreement
    
    def handle_unmatched_clauses(
        self: "ClauseMatcher", 
        non_clause_RERA_data, 
        non_clause_Agreement_data
    ):
        """
        Process non-clause items from RERA and Agreement documents.
        
        Args:
        - non_clause_RERA_data: List of non-clause items from RERA data
        - non_clause_Agreement_data: List of non-clause items from Agreement data
        
        Returns:
        - DataFrame with non-clause items, RERA clauses first, then Agreement clauses
        """
        try:
            # Prepare lists to store non-clause data
            non_clause_data = []
            
            # First, add RERA non-clause items
            for rera_non_clause in non_clause_RERA_data:
                non_clause_data.append({
                    'Template': rera_non_clause.get('clause', ''),
                    'Agreement': '',
                    'doc1_page_num': rera_non_clause.get('page_num', ''),
                    'doc2_page_num': '',
                    'doc1_bb': rera_non_clause.get('bb_box', ''),
                    'doc2_bb': '',
                    'doc1_clause_type': rera_non_clause.get('type', ''),
                    'doc2_clause_type': '',
                    'Similarity': 'Not applicable',
                    'Difference': '',
                    'highlights': '',
                    'score': 0,
                    'Bullets': '',
                    'clause_id': rera_non_clause.get('id', ''),
                    'Heading': rera_non_clause.get('header', '')
                })
            
            # Then, add Agreement non-clause items with blank first columns
            for agreement_non_clause in non_clause_Agreement_data:
                non_clause_data.append({
                    'Template': '',
                    'Agreement': agreement_non_clause.get('clause', ''),
                    'doc1_page_num': '',
                    'doc2_page_num': agreement_non_clause.get('page_num', ''),
                    'doc1_bb': '',
                    'doc2_bb': agreement_non_clause.get('bb_box', ''),
                    'doc1_clause_type': '',
                    'doc2_clause_type': agreement_non_clause.get('type', ''),
                    'Similarity': 'Not applicable',
                    'Difference': '',
                    'highlights': '',
                    'score': 0,
                    'Bullets': '',
                    'clause_id': agreement_non_clause.get('id', ''),
                    'Heading': agreement_non_clause.get('header', '')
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
            
    def model_clause_matcher(self:"ClauseMatcher", RERA_list:list, Agreement_list:list) -> List[Tuple[str, str]]:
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
        clause_text_list = [clause_text for clause_text, clause_id in RERA_list]
        clause_id_list = [clause_id for clause_text, clause_id in RERA_list]
        # Aggregate all agreement texts into a single dictionary
        batch_size = 2
        agreement_text = {index: value for index, value in enumerate(Agreement_list)}

        response_list1 = []
        idx_list = []
        
        for i in range(0, len(clause_text_list), batch_size):
            batch = []
            for k in range(batch_size):
                if i + k < len(clause_text_list):
                    # Correctly pair each RERA_list item with the aggregated agreement_text
                    batch.append((clause_text_list[i + k], agreement_text))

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
                template = clause_text_list[i + j]
                response_list1.append((template, response))
            idx_list.extend(temp_matched_ids)
        matched_in_agreement= [0]*len(response_list1) 
        df = self.doc_get_df(response_list1, matched_in_agreement, clause_id_list)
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
        
    def match_retrieval_clauses(self, template_clauses, agreement_clauses: List[str]):
        """
        Matches template clauses with agreement clauses using vector similarity search.
        Added debug logging to trace data.
        """
        if len(template_clauses) > 0:
            print("DEBUG: Sample template clause:", template_clauses[0])
        if len(agreement_clauses) > 0:
            print("DEBUG: Sample agreement clause:", agreement_clauses[0])
            
        # Check for empty input early to avoid later errors.
        if not template_clauses or not agreement_clauses:
            print("DEBUG: One or both clause lists are empty. Returning empty results.", flush=True)
            empty_df = pd.DataFrame(columns=[
                'Template', 'Agreement', 'Heading', "doc2_page_num", "doc2_bb",
                "doc1_page_num", "doc1_bb", 'doc1_clause_type', 'doc2_clause_type', 'clause_id'
            ])
            return [], [], empty_df

        try:
            # Compute embeddings for agreement clauses.
            agreement_texts = [str(tpl["clause"]) for tpl in agreement_clauses]
            # print("Agreement texts:", agreement_texts, flush=True)
            agreement_embeddings = self.compute_embeddings(agreement_texts)

            # Build a list of template clause IDs.
            template_clause_ids = [tpl["id"] for tpl in template_clauses]

            # Extract clause texts from template clauses and compute embeddings.
            template_texts = [str(tpl["clause"]) for tpl in template_clauses]
            # print("Template texts:", template_texts, flush=True)
            template_embeddings = self.compute_embeddings(template_texts)
            t1 = time.time()
            # Retrieve top-k matches for each template clause.
            match_indices_array, match_scores_array = self.get_top_k_matches_cosine(template_embeddings, agreement_embeddings, k=topk, threshold=threshold)
            print("cosine simiarity time matching: ", time.time()-t1, flush=True)
            # print("match_indices_array shape : ", match_indices_array.shape, flush=True)
            # print("match_scores_array shape: ", match_scores_array.shape, flush=True)
            matched_responses = []
            matched_indices = []
            t2 = time.time()
            for i, tpl in enumerate(template_clauses):
                clause_text = str(tpl["clause"])
                clause_id = tpl["id"]
                doc1_page_num = tpl.get("page_num", None)
                doc1_bb_box = tpl.get("bb_box", None)
                clause_type = tpl.get("type", None)
                clause_heading = tpl.get("header", None)
                doc1_clause_type = tpl.get("type", None)

                # Retrieve the top k matches and scores for this template clause.
                candidate_indices = match_indices_array[i]
                candidate_scores = match_scores_array[i]

                # print("Candidate indices:", candidate_indices, flush=True)
                # print("Candidate scores:", candidate_scores, flush=True)

                # Prepare candidates as lists.
                candidate_options = []
                candidate_original_indices = []
                candidate_scores_list = []
                for idx, score in zip(candidate_indices, candidate_scores):
                    # if idx != -1 and score > 0.6:  # Only consider candidates above a higher threshold.
                        candidate_options.append(agreement_clauses[idx])
                        candidate_original_indices.append(idx)
                        candidate_scores_list.append(score)

                # print("Candidate options:", candidate_options, flush=True)
                # print("Candidate scores list:", candidate_scores_list, flush=True)
                # print("Candidate original indices:", candidate_original_indices, flush=True)

                # If GPT‑4 re‑ranking is enabled and valid candidates exist, call GPT‑4.
                #TODO: check jSON mode for gpt4 api
                #TODO: Parallelize the GPT4 API calls
                if self.gpt4_enabled and candidate_options:
                    system_message = self.prompt.matching_prompt

                    user_prompt = ( f"## Template Clause:\n{clause_text}\n\n" "## Candidate Agreement Clauses:\n" + "\n".join([f"Option {j+1}: {option['clause']}" for j, option in enumerate(candidate_options)]) + "\n" )

                    print("system_message:", system_message, flush=True)                    
                    print("User prompt:", user_prompt, flush=True)

                    messages = [
                        {"role": "system", "content": system_message },
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": user_prompt
                                },
                            ],
                        }
                    ]

                    response = self.generator.generate_response(messages, response_format="json_mode")

                    # Clean the response and parse JSON.
                    # response = response.strip().replace("json", "").replace("```", "").strip()
                    try:
                        print("response : ", response, flush=True)
                        best_match_json = json.loads(response)
                    except Exception as e:
                        best_match_json = {"best_match_option": -1, "justification": "Failed to parse GPT-4 JSON response."}
                    print("best_match_json", best_match_json, flush=True)
                    # Map the GPT‑4 returned option (assumed 1‑based) to the original index.
                    gpt4_option = best_match_json.get("best_match_option", -1)
                    print("gpt4_option", gpt4_option, flush=True)

                    if (gpt4_option != -1 and isinstance(gpt4_option, int) and 0 < gpt4_option <= len(candidate_original_indices)):
                        best_match_index = candidate_original_indices[gpt4_option - 1]
                    else:
                        best_match_index = -1

                    justification = best_match_json.get("justification", "")
                else:
                    # If GPT‑4 is disabled or no candidate meets the threshold, choose the candidate with highest cosine score.
                    if candidate_options:
                        best_match_index = candidate_original_indices[0]
                        justification = f"Top match based on cosine similarity score of {candidate_scores_list[0]:.3f}."
                    else:
                        best_match_index = -1
                        justification = "No valid match found based on cosine similarity."

                # Determine the best matching agreement clause.
                if best_match_index != -1:
                    print("best_match_index ", best_match_index, flush=True)
                    best_agreement = agreement_clauses[best_match_index]
                    best_agreement_clause = best_agreement['clause']
                    print("best_agreement_clause ", best_agreement_clause, flush=True)
                    doc2_page_num = best_agreement["page_num"]
                    doc2_bb = best_agreement.get("bb_box", None)
                    doc2_clause_type = best_agreement.get("type", None)
                else:
                    best_agreement_clause = "No valid match"
                    doc2_page_num = None
                    doc2_bb = None
                    doc2_clause_type = None

                matched_responses.append({
                    "Template": clause_text,
                    "Agreement": best_agreement_clause,
                    "Heading": clause_heading,
                    "doc2_page_num": doc2_page_num,    # Not available from agreement clauses input
                    "doc2_bb": doc2_bb,          # Not available from agreement clauses input
                    "doc1_page_num": doc1_page_num,
                    "doc1_bb": doc1_bb_box,
                    "doc1_clause_type" : doc1_clause_type,
                    "doc2_clause_type" : doc2_clause_type,
                    "clause_id": clause_id,
                    # "justification": justification
                })
                matched_indices.append(best_match_index)

            print("GPT4 based reranker time: ", time.time()-t2, flush=True)
            print("matched_responses :", matched_responses, flush=True )

            matched_flags = [0] * len(matched_responses)  # Customize flags based on your use case.
            response_dataframe = self.doc_get_df(matched_responses, matched_flags, template_clause_ids)
            return matched_responses, matched_indices, response_dataframe

        except Exception as e:
            # print(f"DEBUG: Error in model_clause_matcher: {e}", flush=True)
            # traceback.print_exc()
            error_details = traceback.format_exc()
            print(error_details, flush=True)
            return [], [], None
    
    def gen_response_batch_parallel(self:"ClauseMatcher", system_prompt:str, batch_data:List[Tuple[str, str]]) -> List[str]:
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
            batch_data (List[Tuple[str, str]]): List of tuples containing (Template, Agreement Text).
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
    
    def gen_response_similarity_batch(self:"ClauseMatcher",system_prompt:str, batch_data:List[Tuple[str, str]]) -> List[str]:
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
    
    def doc_get_df(self: "ClauseMatcher",matching_list:list, matched_in_agreement:list,clause_id_list: list) -> pd.DataFrame:
        """
        Creates a DataFrame from the matching list and adds page numbers.
        
        Args:
            matching_list (List[Tuple[str, str]]): List of tuples containing (Template, Agreement).
            matched_in_agreement (List[int]): List of matched indices in agreement.
        
        Returns:
            pd.DataFrame: The constructed DataFrame.
        """
        df = pd.DataFrame(matching_list, columns=['Template', 'Agreement','Heading',"doc2_page_num","doc2_bb","doc1_page_num","doc1_bb",'doc1_clause_type','doc2_clause_type'])
        df['clause_id'] = clause_id_list 
        return df
    
    def compute_cdist_scores_rowwise(self:"ClauseMatcher",df:pd.DataFrame) -> pd.DataFrame:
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

        templates = [self.normalize_clause(text) for text in df['Template'].fillna('').tolist()]
        agreements = [self.normalize_clause(text) for text in df['Agreement'].fillna('').tolist()]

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
        mask = df['score'] == 100
        df.loc[mask, 'Difference'] = 'No difference'
        df.loc[mask, 'highlights'] = df.loc[mask,'Template']
        df.loc[mask, "Bullets"] = "No differences between Template text and Agreement text."
        return df
    
    