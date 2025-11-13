from typing import Mapping
from flask import jsonify, Response,has_request_context
from src.backend.core.command import DZCommand
import pandas as pd
import re
import os
import logging
from collections import Counter
import base64
from threading import Thread
from src.backend.core.handler import (
    clause_extractor_handler
)
import json
import random
import string
from src.backend.utils.timer import Timer
from src.backend.non_functional_block.doc_comparator.clause_matcher import ClauseMatcher
from src.backend.non_functional_block.doc_comparator.clause_comparator import ClauseComparator
from src.backend.non_functional_block.doc_comparator.clause_heading import AddHeader
from src.backend.non_functional_block.doc_comparator.table_extraction import TableExtract
import fitz
import concurrent.futures
from datetime import datetime
from PIL import Image
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.core.handler import generator_handler
from src.backend.core.subscription_handler import SubscriptionHandlerFactory

class Comparedoc(DZCommand):
    def __init__(self):
        pass
    
    @access_required()   
    @trace
    def run(self: "Comparedoc",**kwargs: Mapping) -> jsonify:
        """
        Initiates document comparison and returns the response.
        """
        try:
            with Timer("Comparedoc.run"):
                # Validate files parameter before proceeding
                files = kwargs.get("files")
                if files is None:
                    return jsonify({"error": "No file metadata provided for document comparison."}), 400
                self._subscription_handler = None
                self.files = files
                self._initialize_context(kwargs)
                self._parse_file_metadata(self.files)
                self._clean_doc_names()
                self.audit_document_access()
                response = self.initiate_comparison()
                self._cleanup_context(kwargs)
                return response, 202
        except ValueError as ve:
            # Handle validation errors specifically
            logging.error(f"Validation error in Comparedoc.run: {str(ve)}")
            return jsonify({"error": str(ve)}), 400
        except Exception:
            logging.exception("Failed to initialize matcher/comparator/heading components.")
            return jsonify({"error": "Component initialization failed"}), 500
    
    def _cleanup_context(self: "Comparedoc",context) -> None:
        del context['generator']
        del context['upload_cfg']
        del context['cfg']
        del context['session']
        del context['text_db']
        del context['audit']
        
    def _initialize_context(self: "Comparedoc", context: Mapping) -> None:
        """Initialize required attributes from input kwargs."""
        self.generator = context["generator"]
        self.upload_cfg = context["upload_cfg"]
        self.cfg = context["cfg"]
        self.domain = self.cfg["DOMAIN"]
        self.session = context["session"]
        self.text_db = context["text_db"]
        self.audit = context["audit"]
        self.username = self.session.get("email", None)
    
    def _parse_file_metadata(self: "Comparedoc", files: str) -> None:
        """
        Parses metadata from the input files string using regex.

        Args:
            files (str): A formatted string with metadata for document comparison.

        Raises:
            ValueError: If metadata extraction fails due to regex mismatch.
        """
        # Add validation for None or empty files parameter
        if files is None:
            logger.bind(phase="application").error("Files parameter is None - no file metadata provided")
            raise ValueError("No file metadata provided. Please ensure files are properly uploaded or file IDs are provided.")
        
        if not isinstance(files, str) or not files.strip():
            logger.bind(phase="application").error(f"Invalid files parameter type or empty: {type(files)}, value: {files}")
            raise ValueError("Invalid file metadata format. Expected non-empty string.")
        
        match = re.match(
            r"Document 1 Path: (.*), Document 2 Path: (.*), doc1_id:(.*),doc2_id:(.*),doc1_name:(.*),doc2_name:(.*), task_id:(.*)",
            files
        )
        if match:
            self.file1 = match.group(1)
            self.file2 = match.group(2)
            self.doc1_id = match.group(3)
            self.doc2_id = match.group(4)
            self.doc1_name = match.group(5)
            self.doc2_name = match.group(6)
            self.task_id = match.group(7)
            logger.bind(phase="application").info(f"Extracted Document 1 Path: {self.file1}")
            logger.bind(phase="application").info(f"Extracted Document 2 Path: {self.file2}")
            logger.bind(phase="application").info(f"Task ID: {self.task_id}")
        else:
            logger.bind(phase="application").error(f"Invalid user_input format. Could not extract document paths from: {files}")
            raise ValueError(f"Invalid file metadata format. Expected format: 'Document 1 Path: ..., Document 2 Path: ..., doc1_id:...,doc2_id:...,doc1_name:...,doc2_name:..., task_id:...' but got: {files}")
        
        logging.info(f"Document 1 Path: {self.file1}, Document 2 Path: {self.file2}, Task ID: {self.task_id}")

    
    def _clean_doc_names(self: "Comparedoc") -> None:
        """
        Strips file extensions from doc1_name and doc2_name for display and logging clarity.
        """
        self.doc1_name =  os.path.splitext(self.doc1_name)[0]
        self.doc2_name =  os.path.splitext(self.doc2_name)[0]

    def audit_document_access(self: "Comparedoc")-> None:
        """
        Logs audit entry for document access.

        Raises:
            RuntimeError: If audit logging fails.
        """
        try:
            limit_allowed,jsonfied_response = self.audit.audit_access(
                {
                    "document_id": [self.doc1_id, self.doc2_id], 
                    "subject": f"{self.doc1_name}, {self.doc2_name}", 
                },
                use_function_name_as_class_name=False
            )   
            if not limit_allowed:
                    return jsonfied_response
        except Exception as e:
            logging.exception("Failed to audit document access")
            raise RuntimeError("Audit logging failed") from e

    def initiate_comparison(self: "Comparedoc") -> Response:
        """
        Starts document comparison in a background thread and returns an initial JSON response.

        Args:
            kwargs (Mapping): Runtime keyword arguments for comparison context.

        Returns:
            jsonify: Flask-compatible JSON response with task ID.

        Raises:
            RuntimeError: If comparison thread fails to start.
        """
        try:
            username = self.session.get("email", None)  
            lob = self.session.get("user_lob")
            result_dir = self.upload_cfg['LOCALSTORE']["DOCCOMPARE_FOLDER_RESULT"]
            os.makedirs(result_dir, exist_ok=True)
            start_time = datetime.now().strftime('%H:%M:%S')
            self.text_db.create_comparedoc_entry(self.task_id, username, lob, self.doc1_name, self.doc2_name, self.doc1_id, self.doc2_id, {}, 'Processing', start_time)
            
            logging.info(f"Created new comparison task with ID: {self.task_id}")
            response = jsonify({"message": "Document comparison accepted. You will be notified when the processing is complete.", "taskID": self.task_id})
            # Start comparison processing in a background thread
            process_thread = Thread(
                target=self.process_comparison,
                args=(username, lob, self.file1, self.file2, self.doc1_id, self.doc2_id, self.doc1_name, self.doc2_name, result_dir, self.task_id, self.cfg, self.text_db)
            )
            process_thread.start()
            logging.info(f"Background thread started for task: {self.task_id}")
            
            return response
        except Exception as e:
            logging.exception("Failed to initiate comparison")
            raise RuntimeError("Error occurred while initiating comparison") from e
        
    def generate_random_string(self: "Comparedoc",length=6):
        """
        Generates a random alphanumeric string of specified length.

        Args:
            length (int, optional): Desired string length. Defaults to 6.

        Returns:
            str: Random alphanumeric string.
        """
        # Create a pool of uppercase, lowercase letters and digits.
        characters = string.ascii_letters + string.digits
        # Randomly choose 'length' characters from the pool.
        return ''.join(random.choice(characters) for _ in range(length))

    @trace
    def extract_clause(self: "Comparedoc",doc_id,text_db,cfg,result_dir):
        """
        Extracts clauses and related metadata from a document based on its ID.

        Args:
            doc_id (str): The document ID.
            text_db: Database object to fetch binary content.
            cfg: Configuration dictionary.
            result_dir (str): Directory to store intermediate results.

        Returns:
            tuple: Extracted data, local PDF path, table placeholders, analysis result,
                image paths, page dimensions, and JSON file path.

        Raises:
            RuntimeError: If clause extraction fails.
        """
        task_tmp_dir = os.path.join(result_dir, f"tmp_{self.task_id}")
        os.makedirs(task_tmp_dir, exist_ok=True)
        file = self.get_existing_binary(doc_id, text_db)
        handler = clause_extractor_handler(file, self.generator, result_dir,cfg)
        extracted_data,doc_local_pdf_path,doc_table_placeholder_in_para_list,doc_analyze_read_result,doc_image_paths, doc_page_dimensions = handler.extract_clauses()
        doc_result_dict = doc_analyze_read_result
        # Store JSON in task_tmp_dir
        doc_json_file_path = os.path.join(
            task_tmp_dir, f"ocr_extraction_clauses_{self.generate_random_string()}.json"
        )
        with open(doc_json_file_path, 'w') as json_file:
            json.dump(doc_result_dict, json_file)
        
        return extracted_data,doc_local_pdf_path,doc_table_placeholder_in_para_list,doc_analyze_read_result,doc_image_paths, doc_page_dimensions,doc_json_file_path,task_tmp_dir
    
    @trace    
    def get_matching_clause(self: "Comparedoc",doc1_data,doc2_data):
        """
        Matches clauses between two datasets using rapidfuzz and retrieval logic.

        Args:
            doc1_data: Extracted clauses from document 1.
            doc2_data: Extracted clauses from document 2.

        Returns:
            tuple: Matched dataframe, exact matches, matched clause IDs, unmatched doc2 clauses.

        Raises:
            RuntimeError: If clause matching fails.
        """
        try:
            df_exact_matching, unmatched_doc1_data, unmatched_doc2_data = self.matcher.rapidfuzz_match_clauses(
                doc1_data=doc1_data,
                doc2_data=doc2_data
            )
            matching_list, matched_ids,df = self.matcher.match_retrieval_clauses(unmatched_doc1_data,unmatched_doc2_data)
            return df,df_exact_matching,matched_ids,unmatched_doc2_data
        except Exception as e:
            logging.exception("Clause matching failed")
            raise RuntimeError("Failed to match clauses") from e
        
    def convert_image_to_base64(self: "Comparedoc",image_path):
        """
        Converts an image file to a base64-encoded string.

        Args:
            image_path (str): Path to the image file.

        Returns:
            str: Base64-encoded string of the image.

        Raises:
            RuntimeError: If image conversion fails.
        """
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
        
    def get_image_dimensions(self: "Comparedoc",image_path):
        """
        Gets the dimensions (width, height) of an image.

        Args:
            image_path (str): Path to the image.

        Returns:
            tuple: Width and height of the image.

        Raises:
            RuntimeError: If image dimensions cannot be determined.
        """
        with Image.open(image_path) as img:
            return img.size
    
    def extract_page_number_from_filename(self: "Comparedoc",filename):
        """
        Extracts a page number from a filename using regex.

        Args:
            filename (str): Filename containing a page number pattern.

        Returns:
            int or None: Extracted page number or None if not found.
        """
        match = re.search(r'page_(\d+)', os.path.basename(filename))
        if match:
            return int(match.group(1))
        return None
    
    def get_page_structure(self: "Comparedoc",doc_image_paths,doc_page_dimensions):
        doc_pages_structured = []
        for img_path in doc_image_paths:
            try:
                # Extract actual page number from filename
                page_num = self.extract_page_number_from_filename(img_path)
                if page_num is None:
                    logger.bind(phase="application").warning(f"Warning: Could not extract page number from {img_path}", flush=True)
                    continue
                
                # Convert to base64 and get dimensions
                base64_str = self.convert_image_to_base64(img_path)
                image_size = self.get_image_dimensions(img_path)
                
                # Ensure the page number exists in dimensions dictionary
                if page_num in doc_page_dimensions:
                    page_dimension = doc_page_dimensions[page_num]
                else:
                    logger.bind(phase="application").warning(f"Warning: Page {page_num} not found in doc1_page_dimensions", flush=True)
                    page_dimension = {"width": image_size[0], "height": image_size[1]}
                
                # Create structured data with correct page number
                doc_pages_structured.append({
                    "page_num": page_num,
                    "base64": base64_str,
                    "page_dimension": page_dimension,
                    "image_size": image_size
                })
                
                logger.bind(phase="application").info(f"Successfully processed doc1 page {page_num}", flush=True)
            except Exception as e:
                logger.bind(phase="application").error(f"Error processing image {img_path}: {str(e)}", flush=True)
        
        # Sort by page number to ensure correct order
        doc_pages_structured.sort(key=lambda x: x["page_num"])
        return doc_pages_structured
    
    def ensure_clause_id_column(
        self: "Comparedoc",
        df12: pd.DataFrame,
        df_exact_matching: pd.DataFrame,
        *,                              # ← everything after this is keyword-only
        doc1_clause_col: str = "doc1_clause",
        doc1_col: str = "doc1",
        clause_id_col: str = "clause_id",
        ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Guarantee that *df12* has a column called *clause_id_col*.

        • If the ID column is missing in *df12* but present in *df_exact_matching*,
        pull it across by matching *doc1_clause_col* ↔ *doc1_col*.
        • Otherwise synthesise an ID from the row index.

        Returns
        -------
        (df12_with_ids, df_exact_matching)  # second item unchanged
        """

        # Fast-exit if IDs are already there
        if clause_id_col in df12.columns:
            return df12, df_exact_matching

        # Try to import the IDs from df_exact_matching
        if clause_id_col in df_exact_matching.columns:
            df12 = (
                df12.merge(
                    df_exact_matching[[doc1_col, clause_id_col]],
                    how="left",
                    left_on=doc1_clause_col,
                    right_on=doc1_col,
                )
                .drop(columns=[doc1_col])      # tidy up helper col
            )
        else:
            # Fall back: make a synthetic ID - ENSURE IT'S A STRING
            df12[clause_id_col] = df12.index.astype(str)

        # CRITICAL: Ensure clause_id is always string type for consistency
        df12[clause_id_col] = df12[clause_id_col].astype(str)
        
        return df12, df_exact_matching
    
    def _get_subscription_handler(self):
        """Get subscription handler, creating it safely."""
        if self._subscription_handler is None:
            try:
                # Create with current session, even if empty
                current_session = {}
                if has_request_context() and self.session:
                    current_session = self.session
                else:
                    current_session = {"email": self.username}

                self._subscription_handler = SubscriptionHandlerFactory.create_handler(
                    config=self.cfg,
                    text_db=self.text_db,
                    session=current_session
                )
            except Exception as e:
                logger.error(f"Failed to create subscription handler: {e}")
                self._subscription_handler = None
                
        return self._subscription_handler

    def process_comparison(self: "Comparedoc", username:str,lob:str,file1: str, file2: str, doc1_id: str, doc2_id: str, doc1_name: str, doc2_name: str, result_dir: str, task_id: str,cfg, text_db) -> None:
        """
        Process the comparison of two documents in the background.
        """
        task_tmp_dir = None
        try:
            subscription_handler = self._get_subscription_handler()
            self.generator = generator_handler(config=self.cfg, subscription_handler=subscription_handler)
            # Initialize document handlers
            self.matcher = ClauseMatcher(generator=self.generator, cfg=self.cfg)
            self.comparator = ClauseComparator(generator=self.generator, cfg=self.cfg)
            # self.heading = AddHeader(generator=self.generator)
            self.table_extract = TableExtract(cfg,self.generator)
            doc1_data,doc1_local_pdf_path,doc1_table_placeholder_in_para_list,doc1_analyze_read_result,doc1_image_paths, doc1_page_dimensions,doc1_json_file_path,task_tmp_dir = self.extract_clause(doc1_id,text_db,cfg,result_dir)
            doc2_data,doc2_local_pdf_path,doc2_table_placeholder_in_para_list,doc2_analyze_read_result,doc2_image_paths, doc2_page_dimensions,doc2_json_file_path,task_tmp_dir = self.extract_clause(doc2_id,text_db,cfg,result_dir)
            df,df_exact_matching,matched_ids,unmatched_doc2 = self.get_matching_clause(doc1_data,doc2_data)
            df = self.comparator.get_differences(df,matched_ids,unmatched_doc2,
                                                doc1_json_file_path,doc2_json_file_path,
                                                doc1_local_pdf_path,doc2_local_pdf_path)
            
            del self.comparator
            df = self.matcher.compute_cdist_scores_rowwise(df)
            
            del self.matcher
            # delete self.matcher

            df2 = pd.concat([df, df_exact_matching], ignore_index=True)
            rename_dict = {
                    "Heading" : "section_name",
                    "doc1":"doc1_clause",
                    "doc2" : "doc2_clause",
                    "Similarity": "status",
                    "Page Num doc1": "doc1_page",
                    "Page Num doc2": "doc2_page",
                }
            
            df12 = df2.rename(columns=rename_dict)   
                        
            # Step: Process table from input document
            extracted_table = self.table_extract.extract_table_content_difference_for_all_tables(doc1_json_file_path,doc2_json_file_path,doc1_local_pdf_path,doc2_local_pdf_path)
            
            del self.table_extract
            
            # Response from above method: idx, img, status, difference
            df12 = self.insert_processed_table_in_final_df(df12,extracted_table,doc1_table_placeholder_in_para_list)
            df12, df_exact_matching = self.ensure_clause_id_column(
                    df12,
                    df_exact_matching,
                    doc1_clause_col="doc1_clause",     # optional – uses defaults shown
                    doc1_col="doc1",
                    clause_id_col="clause_id",
                )

            del df_exact_matching
            # Since clause_id is numeric, sort df12 by clause_id using the standard sort
            if 'clause_id' in df12.columns:
                df12['clause_id'] = df12['clause_id'].astype(str)
            # Sort by clause_id (now all strings)
            try:
                df12 = df12.sort_values(by="clause_id").reset_index(drop=True)
            except Exception as e:
                logging.error(f"Error sorting by clause_id: {e}")
                logging.error(f"clause_id unique types: {df12['clause_id'].apply(type).unique()}")
                raise
            final_df = self.sort_by_page_then_clause(df12)        
            final_df = self.mark_clause_when_section_matches(final_df)
            doc1_pages_structured = self.get_page_structure(doc1_image_paths,doc1_page_dimensions)
            doc2_pages_structured = self.get_page_structure(doc2_image_paths,doc2_page_dimensions)
            
            pages_base64 = {
                "doc1_pages_base64": doc1_pages_structured,
                "doc2_pages_base64": doc2_pages_structured
            }
        
            update_payload = {
                "final_df": final_df.to_json(),
                "pages_base64": pages_base64
            }

            # Cleanup the images after conversion
            self.cleanup_images(doc1_image_paths)
            self.cleanup_images(doc2_image_paths)
            self.cleanup_file_path(doc1_json_file_path)
            self.cleanup_file_path(doc2_json_file_path)
            end_time = datetime.now().strftime('%H:%M:%S')
            self.text_db.update_comparedoc_status(task_id,username,lob,doc1_name,doc2_name,doc1_id, doc2_id, json.dumps(update_payload),'completed',end_time)
            logging.info(f"Background comparison processing complete for task_id: {task_id}")
        except Exception as e:
            logging.error(f"Error in background comparison processing: {str(e)}")
            end_time = datetime.now().strftime('%H:%M:%S')
            self.text_db.update_comparedoc_status(task_id, username, lob, doc1_name, doc2_name, doc1_id, doc2_id, {}, 'failed',end_time)
        finally:
            del doc1_table_placeholder_in_para_list
            del doc2_table_placeholder_in_para_list
            del doc1_data
            del doc2_data
            del doc1_analyze_read_result
            del doc2_analyze_read_result
            del df
            del df12
            del final_df
            del pages_base64
            del update_payload
            del doc1_page_dimensions
            del doc2_page_dimensions
            del doc1_image_paths
            del doc2_image_paths
            del doc1_local_pdf_path
            del doc2_local_pdf_path

            # Cleanup temp dir recursively
            if task_tmp_dir and os.path.exists(task_tmp_dir):
                import shutil
                shutil.rmtree(task_tmp_dir, ignore_errors=True)
                logging.info(f"Cleaned up temp dir: {task_tmp_dir}")
                
            
    def sort_by_page_then_clause(self: "Comparedoc",df):
        """
        Sorts the DataFrame so that:
        1) Ascending by page number
        2) Rows with a doc1_clause come first, 
            then rows without a doc1_clause
        3) Ascending by clause_id
        """

        # If doc1_page_num is missing, use doc2_page_num, else doc1_page_num.
        df['page_num'] = df.apply(
            lambda row: row['doc1_page_num'] if pd.notna(row['doc1_page_num']) and str(row['doc1_page_num']).strip() != '' 
                        else row['doc2_page_num'], 
            axis=1
        )
        
        # Convert to numeric, handling both strings and numbers
        def safe_numeric_conversion(val):
            if pd.isna(val) or val == '' or val is None:
                return 9999999
            try:
                return float(val)
            except (ValueError, TypeError):
                return 9999999
        
        df['page_num'] = df['page_num'].apply(safe_numeric_conversion)

        # Create a helper column: 0 if doc1_clause is present/non-empty, else 1
        df['doc1_clause_presence'] = df['doc1_clause'].apply(
            lambda x: 0 if isinstance(x, str) and x.strip() else 1
        )

        # Convert clause_id to numeric for sorting
        def convert_clause_id(val):
            if pd.isna(val) or val == '' or val is None:
                return float('inf')
                
            # If val looks like 'clause_12' or 'table_5', parse out the number
            if isinstance(val, str):
                # Try to extract number from patterns like 'clause_12' or 'table_5'
                if val.lower().startswith("clause_"):
                    num_part = val.split("clause_")[-1]
                    try:
                        return float(num_part)
                    except (ValueError, TypeError):
                        return float('inf')
                elif val.lower().startswith("table_"):
                    num_part = val.split("table_")[-1]
                    try:
                        return float(num_part)
                    except (ValueError, TypeError):
                        return float('inf')

            # If it's already numeric or directly convertible, return float
            try:
                return float(val)
            except (ValueError, TypeError):
                return float('inf')
        
        df['clause_id_numeric'] = df['clause_id'].apply(convert_clause_id)

        # Now perform the multi-column sort in ascending order
        df = df.sort_values(
            by=['page_num', 'doc1_clause_presence', 'clause_id_numeric'], 
            ascending=[True, True, True]
        ).reset_index(drop=True)

        # Cleanup helper columns
        df.drop(columns=['page_num', 'doc1_clause_presence', 'clause_id_numeric'], inplace=True, errors='ignore')

        return df

    def mark_clause_when_section_matches(self: "Comparedoc",df: pd.DataFrame) -> pd.DataFrame:
        # First ensure df has the doc1_clause_type column
        if "doc1_clause_type" not in df.columns:
            df["doc1_clause_type"] = ""
            
        # Only perform the matching where section_name exists and is not NaN/None
        if "section_name" in df.columns:
            # Create a safe mask that checks if section_name and doc1_clause are both non-empty strings and equal
            mask = (df["section_name"].notna() & 
                    df["doc1_clause"].notna() & 
                    (df["section_name"] == df["doc1_clause"]))
                    
            # Set doc1_clause_type to "clause" where the mask is True
            df.loc[mask, "doc1_clause_type"] = "clause"
            
        return df

    def cleanup_file_path(self: "Comparedoc",file_path):
        if os.path.exists(file_path):
            os.remove(file_path)
    
    def cleanup_images(self: "Comparedoc", image_paths):
        for img_path in image_paths:
            if os.path.exists(img_path):
                os.remove(img_path)
     
    @trace           
    def insert_processed_table_in_final_df(self: "Comparedoc", input_df, extracted_tables, doc1_table_placeholder_in_para_list):
        rows_list = []
        
        # Add all original rows with initialized image columns
        for index, row in input_df.iterrows():
            new_row = row.to_dict()  # Convert Series to dict
            new_row["doc1_image"] = " "
            new_row["doc2_image"] = " "
            rows_list.append(new_row)
        
        # Define all expected columns to ensure consistency
        default_columns = {
            "doc1_clause": "",
            "doc2_clause": "",
            "status": "",
            "summary": [],
            "details": "",
            "score": "",
            "doc1_image": "",
            "doc2_image": "",
            "doc1_page_num": "",
            "doc2_page_num": "",
            "section_name": "",
            "clause_id": "",
            "highlighted_doc1": "",
            "highlighted_doc2": "",
            "doc1_bb": [],
            "doc2_bb": [],
            "doc1_clause_type": "",
            "doc2_clause_type": ""
        }
        
        # Process each extracted table independently
        for i, table in enumerate(extracted_tables):
            table_status = table[2].upper()
            comparison_result = table[3]
            doc1_page_number = table[5][0] 
            doc2_page_number = table[5][1]
            
            # Extract structured data
            if isinstance(comparison_result, dict):
                summary_bullets = comparison_result.get("summary", [])
                details_text = comparison_result.get("details", "")
                highlighted_content = comparison_result.get("highlighted", {})
                doc1_highlighted = highlighted_content.get("doc1_text", "")
                doc2_highlighted = highlighted_content.get("doc2_text", "")
            else:
                summary_bullets = [str(comparison_result)] if comparison_result else []
                details_text = str(comparison_result) if comparison_result else ""
                doc1_highlighted = ""
                doc2_highlighted = ""
            
            # Create a fresh row starting from default columns
            table_row = default_columns.copy()
            table_row.update({
                "clause_id": f"table_{i}",  # Already a string
                "highlighted_doc1": str(doc1_highlighted) if doc1_highlighted else "",
                "highlighted_doc2": str(doc2_highlighted) if doc2_highlighted else "",
                "doc1_bb": table[4][0] if table[4][0] else [],
                "doc2_bb": table[4][1] if table[4][1] else [],
                "doc1_clause_type": "clause",
                "doc2_clause_type": "clause",
                "doc1_page_num": str(doc1_page_number) if doc1_page_number else "",  # Convert to string
                "doc2_page_num": str(doc2_page_number) if doc2_page_number else ""   # Convert to string
            })
            
            if table_status == "MISSING":
                table_row.update({
                    "doc1_clause": f"TABLE{i}",
                    "doc2_clause": "",
                    "status": "MISSING",
                    "summary": summary_bullets,
                    "details": details_text,
                    "doc1_image": table[1][0],
                    "doc2_image": "",
                    "doc1_page_num": str(doc1_page_number) if doc1_page_number else "",
                    "doc2_page_num": ""
                })
                
            elif table_status == "NEW":
                table_row.update({
                    "doc1_clause": "",
                    "doc2_clause": f"TABLE{i}",
                    "status": "NEW",
                    "summary": summary_bullets,
                    "details": details_text,
                    "doc1_image": "",
                    "doc2_image": table[1][1],
                    "doc1_page_num": "",
                    "doc2_page_num": str(doc2_page_number) if doc2_page_number else ""
                })
                
            else:
                table_row.update({
                    "doc1_clause": f"TABLE{i}",
                    "doc2_clause": f"TABLE{i}",
                    "status": table_status,
                    "summary": summary_bullets,
                    "details": details_text,
                    "doc1_image": table[1][0],
                    "doc2_image": table[1][1],
                    "doc1_page_num": str(doc1_page_number) if doc1_page_number else "",
                    "doc2_page_num": str(doc2_page_number) if doc2_page_number else ""
                })
            rows_list.append(table_row)
        
        # Create DataFrame from list of dicts
        final_df = pd.DataFrame(rows_list)
        return final_df.reset_index(drop=True)

    def convert_pdf_to_images_base64(self: "Comparedoc",pdf_path):
        """
        Convert PDF pages to base64-encoded images in memory without writing files to disk.
        Uses parallel processing to speed up the conversion.
        """
        try:
            if not os.path.exists(pdf_path) or os.path.getsize(pdf_path) == 0:
                logging.error(f"PDF file not found or empty: {pdf_path}")
                return []

            doc = fitz.open(pdf_path)

            def process_page(page_num):
                """Process a single PDF page and return its base64 representation."""
                page = doc.load_page(page_num)
                pix = page.get_pixmap(alpha=False)
                # Get image bytes in PNG format
                img_bytes = pix.tobytes("png")
                img_base64 = base64.b64encode(img_bytes).decode('utf-8')
                return {"page_num": page_num + 1, "base64": img_base64}

            with concurrent.futures.ThreadPoolExecutor() as executor:
                results = list(executor.map(process_page, range(len(doc))))

            return results
        except Exception as e:
            logging.error(f"Error converting PDF to images: {e}")
            return []
            
    def get_image_base(self: "Comparedoc", pdf_path):
        """
        Converts a PDF to a list of base64-encoded images.
        After processing, the original PDF is removed.
        """
        logging.info("Processing PDF path: %s", pdf_path)
        images_base64 = self.convert_pdf_to_images_base64(pdf_path)
        try:
            os.remove(pdf_path)
            logging.info(f"Removed PDF file: {pdf_path}")
        except Exception as e:
            logging.error(f"Error removing PDF file {pdf_path}: {e}")
        return images_base64
    
    def get_existing_binary(self: "Comparedoc", doc_id: str,textdb) :
        query = """
            SELECT binarycontent
            FROM DocCompare
            WHERE document_id = :document_id
            LIMIT 1;
        """
        result = textdb.execute_query(query, {'document_id': doc_id})
        if result:
            return result[0]['binarycontent']
        return None

    def response_structure(self: "Comparedoc", 
                           result: list,
                           doc1_id: str,
                           doc2_id: str,
                           doc1_name: str,
                           doc2_name: str,
                           excel_base64: dict,
                           cfg,textdb,
                           pages_base64):
        """
        Constructs a structured response for document comparison results.

        Args:
            result (list): A list of dictionaries containing comparison details between two documents.
            doc1_id (str): The unique identifier for the first document.
            doc2_id (str): The unique identifier for the second document.
            doc1_name (str): The name of the first document.
            doc2_name (str): The name of the second document.
            excel_base64 (dict): The base64-encoded string representation of the Excel file containing comparison results.

        Returns:
            A valid Flask response tuple (jsonified dictionary and HTTP status code).

        Raises:
            ValueError: If page numbers are missing or invalid in any comparison clause.
        """
        try:
            sections_dict = {}
            total_status_counter = Counter()

            for i, item in enumerate(result):
                # Earlier part where header based groupings were in place
                #section_name = item.get("section_name", f"section{i+1}")
                # Get page_num so as to do grouping based on page_num as page_section_name
                page_num = item.get("doc1_page_num") or item.get("doc2_page_num")
                section_name = "Page " + str(page_num)

                # Initialize the section if it doesn't exist yet
                if section_name not in sections_dict:
                    sections_dict[section_name] = {
                        "section_name": section_name,
                        "clauses": [],
                        "SAME": 0,
                        "DIFFERENT": 0,
                        "MISSING": 0,
                        "NEW": 0,
                        "NOT APPLICABLE": 0
                    }

                # raw_status = item.get("status", "").upper()
                # mapped_status = STATUS_MAPPING.get(raw_status, "UNKNOWN")

                if item is None:
                    item = {"status": "DIFFERENT", "summary": [], "details": ""}
                # Now safely get status
                mapped_status = str(item.get("status", "")).upper()
                if mapped_status == "SAME":
                    sections_dict[section_name]["SAME"] += 1
                elif mapped_status == "DIFFERENT":
                    sections_dict[section_name]["DIFFERENT"] += 1
                elif mapped_status == "MISSING":
                    sections_dict[section_name]["MISSING"] += 1
                elif mapped_status == "NEW":
                    sections_dict[section_name]["NEW"] += 1
                elif mapped_status == "NOT APPLICABLE":
                    sections_dict[section_name]["NOT APPLICABLE"] += 1
                else:
                    logging.warning(f"Unknown status '{mapped_status}' encountered. Assigned to 'UNKNOWN'.")

                total_status_counter[mapped_status] += 1

                # Extract page numbers from doc1_page_num and doc2_page_num
                doc1_page_num = item.get("doc1_page_num")
                doc2_page_num = item.get("doc2_page_num")
                
                doc1_clause_type = item.get("doc1_clause_type")
                doc2_clause_type = item.get("doc2_clause_type")
                                
                # Ensure bounding box fields are lists
                doc1_bb = item.get("doc1_bb", [])
                if not isinstance(doc1_bb, list):
                    doc1_bb = []
                doc2_bb = item.get("doc2_bb", [])
                if not isinstance(doc2_bb, list):
                    doc2_bb = []
                                           
                # Check if clause is same as header, if so then mark it as BOLD Header
                doc1_clause = item.get("doc1_clause")
                doc1_header = item.get("section_name")
                if doc1_clause == doc1_header:
                    header_flag = "BOLD"
                else:
                    header_flag = "NORMAL"
                # Build the clause dictionary with all required fields
                clause_dict = {
                    "Id": str(i),
                    "doc1_clause": item.get("doc1_clause", ""),
                    "doc2_clause": item.get("doc2_clause", ""),
                    "status": mapped_status,
                    "summary": item.get("summary", ""),
                    "details": item.get("details", ""),
                    "score": item.get("score", ""),
                    "doc1_page_num": doc1_page_num,
                    "doc2_page_num": doc2_page_num,
                    "doc1_image": item.get("doc1_image", ""),
                    "doc2_image": item.get("doc2_image", ""),
                    "doc1_bb": doc1_bb,
                    "doc2_bb": doc2_bb,
                    "header_flag": header_flag,
                    "doc1_clause_type": doc1_clause_type,
                    "doc2_clause_type": doc2_clause_type
                }
                sections_dict[section_name]["clauses"].append(clause_dict)

            comparison_result_sections = list(sections_dict.values())
            total_status_counts = {
                "SAME": total_status_counter.get("SAME", 0),
                "DIFFERENT": total_status_counter.get("DIFFERENT", 0),
                "MISSING": total_status_counter.get("MISSING", 0),
                "NEW": total_status_counter.get("NEW", 0),
                # "UNKNOWN": total_status_counter.get("UNKNOWN", 0)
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
                    "pages_base64":pages_base64,
                    "excel_file": excel_base64
                },
                "content_type": "DzCompareUiComponent"
            }
            # Return a valid Flask response tuple (jsonified dict and HTTP status code)
            return jsonify(output_response), 200

        except Exception:
            logging.exception("Error in response_structure")
            return jsonify({
                "status": "ERROR",
                "message": "Failed to generate comparison response. Please try again later."
            }), 500
