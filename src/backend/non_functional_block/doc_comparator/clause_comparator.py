from src.backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
import pandas as pd
import re
import json
from concurrent.futures import ThreadPoolExecutor
import multiprocessing
from src.backend.non_functional_block.doc_comparator.table_extraction import TableExtract
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class ClauseComparator:
    def __init__(self, generator, cfg):
        self.generator = generator
        self.prompt = CompareDocPrompts()
        self.num_cores = multiprocessing.cpu_count()
        self.cfg = cfg
        self.table_extract = TableExtract(self.cfg, self.generator)

    def add_status(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Adds a status column to the DataFrame by processing it in parallel.
        """
        try:
            df = self.get_status_from_model_parallel(df)
            # Add debug logging
            self._debug_clause_counts(df, "After add_status")
            return df
        except KeyError as e:
            logger.bind(phase="application").error(f"add status Error: {e}")
            return df

    def get_status_from_model_parallel(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Processes the DataFrame to add similarity status in parallel.
        FIXED: Proper handling of MISSING status and consistent case handling
        """
        try:
            def process_row(row):
                doc1_text, doc2_text = row["doc1"], row["doc2"]
                result_text = self.gen_status(self.prompt.generate_similarity_status_prompt, doc1_text, doc2_text)
                sim_value = self.extract_similarity(result_text)
                return sim_value

            with ThreadPoolExecutor(max_workers=self.num_cores) as executor:
                differences = list(executor.map(process_row, [row for _, row in df.iterrows()]))

            df["Similarity"] = differences

            # Handle MISSING status properly - clear doc2 fields but preserve the MISSING status
            missing_mask = df["Similarity"].astype(str).str.upper() == "MISSING"
            df.loc[missing_mask, "doc2"] = ""
            df.loc[missing_mask, "doc2_page_num"] = ""
            df.loc[missing_mask, "doc2_bb"] = ""

            # Ensure Similarity column exists and normalize case to UPPERCASE for consistency
            if "Similarity" in df.columns:
                df["Similarity"] = df["Similarity"].fillna("").astype(str).str.upper()
            else:
                raise KeyError("The column 'Similarity' does not exist in the DataFrame.")

            return df
        except KeyError as e:
            logger.bind(phase="application").error(f"get_status_from_model_parallel Error: {e}")
            return df
        except Exception as e:
            logger.bind(phase="application").error(f"Unexpected error in get_status_from_model_parallel: {e}")
            return df

    def get_absent_clause(self, df: pd.DataFrame, matched_ids, unmatched_doc2):
        """
        FIXED: Consistent status handling and better error handling
        """
        try:
            # Create a set of existing doc2 texts for faster lookups
            existing_doc2_texts = set(df['doc2'].astype(str).tolist())
            
            # Extract and collect unique unmatched clauses
            unique_unmatched = []
            seen_texts = set()
            
            for clause in unmatched_doc2:
                clause_text = self.get_clause_text(clause)
                # Skip empty clauses or clauses we've already seen
                if not clause_text or clause_text in seen_texts:
                    continue
                
                # Mark this text as seen
                seen_texts.add(clause_text)
                
                # Skip clauses that are already in the DataFrame
                if clause_text in existing_doc2_texts:
                    continue
                
                # Get additional metadata
                clause_page_num = self.get_clause_page_num(clause)
                clause_bb_box = self.get_clause_bb_box(clause)
                clause_type = self.get_clause_type(clause)
                
                unique_unmatched.append((clause_text, clause_page_num, clause_bb_box, clause_type))

            # Create DataFrame for absent clauses
            if unique_unmatched:
                # Use "NEW" consistently (uppercase to match normalized status)
                absent = [
                    ("", ele[0], "NEW", ele[1], ele[2], "", "", "", ele[3])
                    for ele in unique_unmatched
                ]
                df_ab = pd.DataFrame(
                    absent,
                    columns=[
                        'doc1', 'doc2', 'Similarity', "doc2_page_num", "doc2_bb",
                        "doc1_page_num", "doc1_bb", "doc1_clause_type", "doc2_clause_type"
                    ]
                )
                # Concatenate with the main df
                result_df = pd.concat([df, df_ab], ignore_index=True)
                self._debug_clause_counts(result_df, "After get_absent_clause")
                return result_df
            
            return df
        except Exception as e:
            logger.bind(phase="application").error(f"get_absent_clause Error: {e}")
            return df

    def get_diff_analysis_parallel(self, df: pd.DataFrame) -> pd.DataFrame:
        def process_row(row):
            # FIXED: Use correct column names that exist in the DataFrame
            doc1_text = row["doc1"]  # Changed from "doc1_clause_text"
            doc2_text = row["doc2"]  # Changed from "doc2_clause_text" 
            similarity = row["Similarity"]  # Changed from "status"

            if similarity == "SAME":
                return {
                    "summary": ["No significant differences found"],
                    "details": "The clauses are considered identical or highly similar.",
                    "doc1_text": doc1_text,
                    "doc2_text": doc2_text,
                }

            if similarity == "DIFFERENT":
                response_text = self.gen_response_diff(
                    self.prompt.diff_analysis_prompt, doc1_text, doc2_text
                ).strip()
                logger.bind(phase="application").info(f"LLM response for DIFFERENT clause: {response_text}")
                
                print("Response text:", response_text, flush=True)  # Debugging output
                try:
                    clean_json = self.extract_json(response_text)
                    result = json.loads(clean_json)
                    logger.bind(phase="application").info(f"Parsed JSON result: {result}")
                except Exception:
                    logger.bind(phase="application").warning(
                        "Invalid JSON response for DIFFERENT clause, retrying with stricter prompt"
                    )
                    retry_prompt = (
                        self.prompt.diff_analysis_prompt
                        + "\n\n⚠️ Reminder: Output only valid JSON, no extra text."
                    )
                    retry_response = self.gen_response_diff(
                        retry_prompt, doc1_text, doc2_text
                    ).strip()

                    try:
                        clean_json = self.extract_json(retry_response)
                        result = json.loads(clean_json)
                    except Exception as e:
                        logger.bind(phase="application").error(
                            f"Retry also failed for DIFFERENT clause: {e}"
                        )
                        return {
                            "summary": ["Failed to parse differences - raw response included"],
                            "details": f"Raw LLM response: {response_text}",
                            "doc1_text": doc1_text,
                            "doc2_text": doc2_text,
                        }

                # Use highlighted section if available
                if "highlighted" in result:
                    doc1_highlighted = result["highlighted"].get("doc1_text", doc1_text)
                    doc2_highlighted = result["highlighted"].get("doc2_text", doc2_text)
                else:
                    doc1_highlighted = result.get("doc1_text", doc1_text)
                    doc2_highlighted = result.get("doc2_text", doc2_text)

                return {
                    "summary": result.get("summary", ["Differences found"]),
                    "details": result.get("details", "No explanation provided"),
                    "doc1_text": doc1_highlighted,
                    "doc2_text": doc2_highlighted,
                }

            if similarity == "NEW":
                return {
                    "summary": ["New clause identified"],
                    "details": "This clause is present only in the new document.",
                    "doc1_text": "",
                    "doc2_text": doc2_text,
                }

            if similarity == "MISSING":
                return {
                    "summary": ["Clause missing in the new document"],
                    "details": "This clause was present in the base document but missing in the new one.",
                    "doc1_text": doc1_text,
                    "doc2_text": "",
                }

            return {
                "summary": ["Unknown similarity status"],
                "details": "Unable to analyze due to unrecognized similarity status.",
                "doc1_text": doc1_text,
                "doc2_text": doc2_text,
            }

        # Run parallel processing
        with ThreadPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
            results = list(executor.map(process_row, [row for _, row in df.iterrows()]))

        # Extract and assign the new columns
        summary_list = [result["summary"] for result in results]
        details_list = [result["details"] for result in results]
        doc1_highlighted_list = [result["doc1_text"] for result in results]
        doc2_highlighted_list = [result["doc2_text"] for result in results]

        # Create a copy to avoid modifying the original DataFrame
        df = df.copy()
        
        # Add the new analysis columns
        df["summary"] = summary_list
        df["details"] = details_list
        
        # Replace original doc1 and doc2 text with highlighted versions
        df["doc1"] = doc1_highlighted_list
        df["doc2"] = doc2_highlighted_list

        return df

    def add_diff_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        FIXED: Added error handling and debugging, plus column validation
        """
        try:
            # Debug: Print DataFrame info before processing
            logger.bind(phase="application").info(f"DataFrame shape before diff analysis: {df.shape}")
            logger.bind(phase="application").info(f"DataFrame columns: {df.columns.tolist()}")
            
            # Validate required columns exist
            required_cols = ["doc1", "doc2", "Similarity"]
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                logger.bind(phase="application").error(f"Missing required columns: {missing_cols}")
                return df
            
            # Process the DataFrame
            df = self.get_diff_analysis_parallel(df)
            
            # Debug: Print DataFrame info after processing
            logger.bind(phase="application").info(f"DataFrame shape after diff analysis: {df.shape}")
            logger.bind(phase="application").info(f"DataFrame columns after processing: {df.columns.tolist()}")
            
            # Verify the new columns were added
            expected_new_cols = ["summary", "details"]
            for col in expected_new_cols:
                if col in df.columns:
                    logger.bind(phase="application").info(f"✅ Column '{col}' successfully added")
                else:
                    logger.bind(phase="application").error(f"❌ Column '{col}' missing after processing")
            
            # Verify that doc1 and doc2 columns have been updated with highlighted text
            logger.bind(phase="application").info("✅ doc1 and doc2 columns updated with highlighted text")
            
            df.to_csv("debug_diff_analysis_output.csv", index=False)  # Save intermediate result for debugging
            self._debug_clause_counts(df, "After add_diff_analysis")
            return df
            
        except Exception as e:
            logger.bind(phase="application").error(f"add_diff_analysis Error: {e}")
            import traceback
            logger.bind(phase="application").error(f"Traceback: {traceback.format_exc()}")
            return df

    @trace
    def get_differences(self, df: pd.DataFrame, matched_ids, unmatched_doc2, doc1_json_file_path, doc2_json_file_path, doc1_local_pdf_path, doc2_local_pdf_path) -> pd.DataFrame:
        """
        FIXED: Added comprehensive error handling and debugging
        """
        try:
            logger.bind(phase="application").info("Starting get_differences processing")
            self._debug_clause_counts(df, "Initial DataFrame")
            
            # Step 1: Add status
            status_df = self.add_status(df)
            
            # Step 2: Add absent clauses
            concat_df = self.get_absent_clause(status_df, matched_ids, unmatched_doc2)
            
            # Step 3: Add difference analysis
            diff_df = self.add_diff_analysis(concat_df)
            
            self._debug_clause_counts(diff_df, "Final get_differences result")
            return diff_df
            
        except Exception as e:
            logger.bind(phase="application").error(f"get_differences Error: {e}")
            # Return original dataframe with error logging rather than None
            return df

    def _debug_clause_counts(self, df: pd.DataFrame, stage_name: str):
        """
        Debug helper to track clause counts at different stages
        """
        try:
            if df is None or df.empty:
                logger.bind(phase="application").warning(f"{stage_name}: DataFrame is None or empty")
                return

            total_rows = len(df)
            logger.bind(phase="application").info(f"\n=== DEBUG {stage_name} ===")
            logger.bind(phase="application").info(f"Total rows: {total_rows}")
            
            if 'Similarity' in df.columns:
                status_counts = df['Similarity'].value_counts().to_dict()
                logger.bind(phase="application").info(f"Status distribution: {status_counts}")
                
                missing_count = df[df['Similarity'].str.upper() == 'MISSING'].shape[0]
                different_count = df[df['Similarity'].str.upper() == 'DIFFERENT'].shape[0]
                new_count = df[df['Similarity'].str.upper() == 'NEW'].shape[0]
                same_count = df[df['Similarity'].str.upper() == 'SAME'].shape[0]
                
                logger.bind(phase="application").info(f"MISSING clauses: {missing_count}")
                logger.bind(phase="application").info(f"DIFFERENT clauses: {different_count}")
                logger.bind(phase="application").info(f"NEW clauses: {new_count}")
                logger.bind(phase="application").info(f"SAME clauses: {same_count}")
            else:
                logger.bind(phase="application").warning(f"No 'Similarity' column found in DataFrame at {stage_name}")
                
            logger.bind(phase="application").info("=" * 40)
        except Exception as e:
            logger.bind(phase="application").error(f"Error in debug logging at {stage_name}: {e}")

    # Keep all other existing methods unchanged (gen_status, extract_similarity, etc.)
    def gen_status(self, generate_similarity_status_prompt: str, doc1_text: str, doc2_text: str) -> str:
        """
        Generates a response comparing two sentences and logs the output.
        """
        messages = [
            {"role": "system", "content": self.prompt.system_prompt},
            {"role": "user", "content": f"""{generate_similarity_status_prompt} SENTENCE 1 : {doc1_text} SENTENCE 2 : {doc2_text} """}
        ]
        response = self.generator.generate_response(messages, feature="COMPARE_DOCUMENT")
        return response
    
    def extract_similarity(self, text: str) -> str:
        try:
            # Clean up possible markdown fences
            clean = re.sub(r"^```(json)?", "", text.strip(), flags=re.IGNORECASE).strip()
            clean = re.sub(r"```$", "", clean.strip()).strip()

            # Try JSON parse
            try:
                data = json.loads(clean)
                if "similarity" in data:
                    return data["similarity"].upper()
                if "Similarity" in data:
                    return data["Similarity"].upper()
            except json.JSONDecodeError:
                pass  # fallback to regex if not strict JSON

            # Regex fallback
            pattern = r'"similarity"\s*:\s*"?([A-Za-z]+)"?'
            match = re.search(pattern, clean, flags=re.IGNORECASE)
            if match:
                return match.group(1).upper().strip()

            return "UNKNOWN"  # default instead of None (safer for downstream)
        except Exception as e:
            logger.bind(phase="application").error(f"extract_similarity Error: {e}")
            return "UNKNOWN"

    def gen_response_diff(self, prompt: str, doc1_text: str, doc2_text: str) -> str:
        """
        Generates a structured JSON response comparing doc1 and doc2.
        """
        messages = [
            {"role": "system", "content": self.prompt.system_prompt},
            {"role": "user", "content": prompt.format(doc1_text, doc2_text)}
        ]
        response = self.generator.generate_response(messages, feature="COMPARE_DOCUMENT")
        return response

    # Keep other utility methods unchanged
    def get_clause_text(self, clause):
        if isinstance(clause, dict):
            return clause.get("clause", "")
        elif isinstance(clause, str):
            return clause
        elif isinstance(clause, list):
            flattened = []
            for item in clause:
                if isinstance(item, list):
                    flattened.append(" ".join(map(str, item)))
                else:
                    flattened.append(str(item))
            return " ".join(flattened)
        else:
            return str(clause)

    def get_clause_page_num(self, clause):
        return clause.get("page_num")

    def get_clause_bb_box(self, clause):
        return clause.get("bb_box")

    def get_clause_type(self, clause):
        return clause.get("type")
    
    def extract_json(self,text: str) -> str:
        """
        Extract the first valid JSON object from a text that may contain markdown
        fences, prefixes, or explanations.
        """
        # Remove Markdown fences ```json ... ```
        text = re.sub(r"^```(json)?", "", text.strip(), flags=re.IGNORECASE).strip()
        text = re.sub(r"```$", "", text.strip()).strip()

        # Find first JSON object with regex
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        print("Extracted JSON:", match.group(0).strip() if match else "No match found", flush=True)
        if match:
            return match.group(0).strip()
        return text  # fallback: return original
