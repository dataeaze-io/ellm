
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

class ClauseMatcher:
    def __init__(self,generator):
        self.generator = generator
        self.prompt = CompareDocPrompts()
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.vector_store = InMemoryVectorStore(self.embeddings)
    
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
        Converts a clause into a single string, with robust handling of different input types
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
        RERA_list: List[str],
        Agreement_list: List[str],
        RERA_headings: List[str],
        Agreement_headings: List[str],
        clause_id: List[str]
    ) -> Tuple[pd.DataFrame, List[str], List[str]]:
        """
        Uses RapidFuzz's cdist for batch processing to find matches efficiently,
        with normalization to handle case-insensitive and spacing issues.
        Matches clauses even if headings are not available.
        """
        # Normalize text for consistent comparison
        normalized_rera_list = [self.normalize_clause(rera) for rera in RERA_list]
        normalized_agreement_list = [self.normalize_clause(agreement) for agreement in Agreement_list]
        batch_size = 100
        matches = []
        matched_rera_indices = []
        matched_agreement_indices = []
        matched_agreement_set = set()
        matched_headings = []  # Store headings separately
        matched_clause_ids = []
        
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
                similarity_threshold = 100 
                
                if best_match_score >= similarity_threshold:
                    # Add the clause match regardless of heading availability
                    if rera_idx < len(RERA_list) and best_match_idx < len(Agreement_list):
                        matches.append((RERA_list[rera_idx], Agreement_list[best_match_idx]))
                        matched_rera_indices.append(rera_idx)
                        matched_agreement_indices.append(best_match_idx)
                        matched_agreement_set.add(best_match_idx)
                        
                        # Try to get heading if available, otherwise use None
                        try:
                            if rera_idx < len(RERA_headings):
                                matched_headings.append(RERA_headings[rera_idx])
                            else:
                                matched_headings.append(None)
                        except (IndexError, TypeError):
                            matched_headings.append(None)
                            
                        try:
                            if rera_idx < len(clause_id):
                                matched_clause_ids.append(clause_id[rera_idx])
                            else:
                                matched_clause_ids.append(None)
                        except (IndexError, TypeError):
                            matched_clause_ids.append(None)
        
        # Get unmatched items
        unmatched_rera = [
            (rera, clause_id[idx]) for idx, rera in enumerate(RERA_list)
            if idx not in matched_rera_indices
        ]
        
        unmatched_agreement = [
            agreement for idx, agreement in enumerate(Agreement_list)
            if idx not in matched_agreement_set
        ]
        
        # Create DataFrame with matches
        df_exact_matching = pd.DataFrame(matches, columns=['Template', 'Agreement'])
        df_exact_matching['Similarity'] = 'exact'
        df_exact_matching['Difference'] = 'No difference'
        df_exact_matching['highlights'] = df_exact_matching['Template']
        df_exact_matching['score'] = 100
        df_exact_matching["Bullets"] = "No differences between Template text and Agreement text."
        df_exact_matching['clause_id'] = matched_clause_ids
        
        # Add headings only where they exist
        if any(h is not None for h in matched_headings):
            df_exact_matching['Heading'] = matched_headings
            # Ensure consistent column order with heading
            columns = ['clause_id','Heading', 'Template', 'Agreement', 'Similarity', 
                    'Difference', 'highlights', 'score', 'Bullets']
        else:
            # Skip heading column if no valid headings exist
            columns = ['clause_id','Template', 'Agreement', 'Similarity', 
                    'Difference', 'highlights', 'score', 'Bullets']
        
        df_exact_matching = df_exact_matching[columns]
        
        return df_exact_matching, unmatched_rera, unmatched_agreement
        
        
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
        
        Args:
            clause_texts (List[str]): List of clause texts.
        
        Returns:
            List[Document]: List of Document objects with metadata.
        """
        document_list = []
    
        for index, clause in enumerate(clause_texts, start=1):
            # Convert clause to a single string using get_clause_text
            clause_text = self.get_clause_text(clause)
            print("Processing Clause:", clause_text, flush=True)
            
            if clause_text:
                document = Document(
                    page_content=clause_text,
                    metadata={"clause_id": index}
                )
                document_list.append(document)
        
        print("Total sub-clauses added to index:", len(document_list), flush=True)
        return document_list

    def match_retrieval_clauses(self, template_clauses: List[Tuple[str, str]], agreement_clauses: List[str]) -> Tuple[List[Tuple[str, str]], List[int], object]:
        """
        Matches clauses from the agreement list to the template list using similarity search.
        
        Args:
            template_clauses (List[Tuple[str, str]]): List of template clause texts and IDs.
            agreement_clauses (List[str]): List of agreement clause texts.
        
        Returns:
            Tuple[List[Tuple[str, str]], List[int], object]: Matched responses, corresponding indices, and DataFrame.
        """
        print("Agreement Clauses:", agreement_clauses, flush=True)
        
        documents = self.convert_clauses_to_documents(agreement_clauses)
        self.vector_store.add_documents(documents=documents)
        
        template_clause_ids = [clause_id for _, clause_id in template_clauses]
        
        matched_responses = []
        matched_indices = []
        
        for clause_text, clause_id in template_clauses:
            print("Processing Query Clause:", clause_text, flush=True)
            clause_text = str(clause_text)
            matched_documents = self.vector_store.similarity_search(clause_text, k=1)
            
            if matched_documents:
                best_match = matched_documents[0]
                matched_responses.append((clause_text, best_match.page_content))
                matched_indices.append(best_match.metadata["clause_id"])
            else:
                print("No matching clause found.")
        
        matched_flags = [0] * len(matched_responses)
        response_dataframe = self.doc_get_df(matched_responses, matched_flags, template_clause_ids)
        
        return matched_responses, matched_indices, response_dataframe
    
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
        df = pd.DataFrame(matching_list, columns=['Template', 'Agreement'])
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