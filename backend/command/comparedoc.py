from typing import Mapping
from flask import jsonify
from backend.core.command import DZCommand
import pandas as pd
import re
import os
import logging
from collections import Counter
import base64
import io 
from threading import Thread
from backend.core.handler import (
    clause_extractor_handler
)
import json
import random
import string
from backend.utils.timer import Timer
from backend.non_functional_block.doc_comparator.clause_matcher import ClauseMatcher
from backend.non_functional_block.doc_comparator.clause_comparator import ClauseComparator
from backend.non_functional_block.doc_comparator.clause_heading import AddHeader
from backend.non_functional_block.doc_comparator.table_extraction import TableExtract
import fitz
import concurrent.futures
from datetime import datetime
from PIL import Image
from backend.non_functional_block.rbac.access_required import access_required

class Comparedoc(DZCommand):
    def __init__(self):
        pass
    
    @access_required()    
    def run(self: "Comparedoc",**kwargs: Mapping) -> jsonify:
        """
        Initiates document comparison and returns the response.
        """
        try:
            with Timer("Comparedoc.run"):
                self.generator = kwargs["generator"]
                self.upload_cfg=kwargs["upload_cfg"]
                self.cfg  = kwargs["cfg"]
                # self.doc_compare_folder_path =self.upload_cfg['LOCALSTORE']['DOCCOMPARE_FOLDER']
                self.domain = self.cfg["DOMAIN"]
                self.session = kwargs["session"]
                username = self.session.get("email", None)  
                lob = self.session.get("user_lob")
                self.text_db = kwargs["text_db"]
                self.audit = kwargs["audit"]
                files = kwargs["files"]
                result_dir = self.upload_cfg['LOCALSTORE']["DOCCOMPARE_FOLDER_RESULT"]
                os.makedirs(result_dir, exist_ok=True)
                self.matcher = ClauseMatcher(generator=self.generator,cfg = self.cfg)
                self.comparator = ClauseComparator(generator=self.generator,cfg = self.cfg)
                self.heading = AddHeader(generator=self.generator)
                # Extract paths using regex
                match = re.match(
                    r"Document 1 Path: (.*), Document 2 Path: (.*), doc1_id:(.*),doc2_id:(.*),doc1_name:(.*),doc2_name:(.*), task_id:(.*)",
                    files
                )
                if match:
                    file1 = match.group(1)
                    file2 = match.group(2)
                    doc1_id = match.group(3)
                    doc2_id = match.group(4)
                    doc1_name = match.group(5)
                    doc2_name = match.group(6)
                    task_id = match.group(7)
                    print(f"Extracted Document 1 Path: {file1}")
                    print(f"Extracted Document 2 Path: {file2}")
                    print(f"Task ID: {task_id}")
                else:
                    print("Invalid user_input format. Could not extract document paths.")

                                    
                    # Print the extracted paths
                    print(f"Extracted Document 1 Path: {file1}")
                    print(f"Extracted Document 2 Path: {file2}")
                    print(f"task id:{task_id}")

                doc1_name =  os.path.splitext(doc1_name)[0]
                doc2_name =  os.path.splitext(doc2_name)[0]
                self.audit.audit_access(
                        {
                            "document_id": [doc1_id, doc2_id],  # Include both document IDs as a list
                            "subject": f"{doc1_name}, {doc2_name}",  # Include both document names
                        },
                        use_function_name_as_class_name=False
                    )    
                result = {}
                logging.info(f"LOB Value: {lob}")
                start_time = datetime.now().strftime('%H:%M:%S')
                self.text_db.create_comparedoc_entry(task_id,username,lob,doc1_name,doc2_name,doc1_id, doc2_id,result,'Processing',start_time)
                logging.info(f"Created new comparison task with ID: {task_id}")
                
                response = jsonify({"message": "Document comparison accepted. You will be notified when the processing is complete.","taskID":task_id})
                process_thread = Thread(
                target=self.process_comparison,
                args=(username,lob, file1, file2, doc1_id, doc2_id, doc1_name, doc2_name, result_dir, task_id,self.cfg , self.text_db)
                )
                process_thread.start()
                logging.info(f"Background thread started for task: {task_id}")

                return response, 202
        except Exception:
            logging.error("Error in document comparison run method")
            return jsonify({"error": "An unexpected error occurred."}), 500
    


    def generate_random_string(self,length=6):
        # Create a pool of uppercase, lowercase letters and digits.
        characters = string.ascii_letters + string.digits
        # Randomly choose 'length' characters from the pool.
        return ''.join(random.choice(characters) for _ in range(length))

 
    def process_comparison(self: "Comparedoc", username:str,lob:str,file1: str, file2: str, doc1_id: str, doc2_id: str, doc1_name: str, doc2_name: str, result_dir: str, task_id: str,cfg, text_db) -> None:
        """
        Process the comparison of two documents in the background.
        """
        try:
            self.table_extract = TableExtract(cfg)
            file1 = self.get_existing_binary(doc1_id, text_db)
            handler1 = clause_extractor_handler(file1, self.generator, result_dir,cfg)
            
            print("STEP 1 extracting clauses of doc1", flush=True)
            start_timestamp = datetime.now().timestamp()
            print("Step 1 time start extract from doc1 timestamp", start_timestamp, flush =True)
            RERA_data,doc1_local_pdf_path,doc1_table_placeholder_in_para_list,doc1_analyze_read_result,doc1_image_paths, doc1_page_dimensions = handler1.extract_clauses()
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 1 END to extract time", total_time, flush =True)
            # doc1_result_dict = doc1_analyze_read_result.as_dict()
            doc1_result_dict = doc1_analyze_read_result
            doc1_json_file_path = "ocr_extraction_clauses" + self.generate_random_string() + ".json"
            with open(doc1_json_file_path, 'w') as json_file:
                json.dump(doc1_result_dict, json_file)

            file2 = self.get_existing_binary(doc2_id, text_db)
            handler2 = clause_extractor_handler(file2, self.generator, result_dir,cfg)

            start_timestamp = datetime.now().timestamp()
            print("Step 2 extract clause from doc2 timestamp", start_timestamp, flush =True)
            Agreement_data,doc2_local_pdf_path,doc2_table_placeholder_in_para_list,doc2_analyze_read_result,doc2_image_paths, doc2_page_dimensions = handler2.extract_clauses()
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 2 END to extract time", total_time, flush =True)
            
            # doc2_result_dict = doc2_analyze_read_result.as_dict()
            doc2_result_dict = doc2_analyze_read_result
            doc2_json_file_path = "ocr_extraction_clauses" + self.generate_random_string() + ".json"
            with open(doc2_json_file_path, 'w') as json_file:
                json.dump(doc2_result_dict, json_file)

            start_timestamp = datetime.now().timestamp()
            print("Step 3 executing rapidfuzz timestamp", start_timestamp, flush =True)
            df_exact_matching, unmatched_rera, unmatched_agreement = self.matcher.rapidfuzz_match_clauses(
                RERA_data=RERA_data,
                Agreement_data=Agreement_data
            )
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 3 END to extract time", total_time, flush =True)

            start_timestamp = datetime.now().timestamp()
            print("Step 4 identifying matching clauses timestamp", start_timestamp, flush =True)
            matching_list, matched_ids,df = self.matcher.match_retrieval_clauses(unmatched_rera,unmatched_agreement)
            df = self.comparator.get_differences(df,matched_ids,unmatched_agreement,
                                                doc1_json_file_path,doc2_json_file_path,
                                                doc1_local_pdf_path,doc2_local_pdf_path)
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 4 END to extract time", total_time, flush =True)
            
            start_timestamp = datetime.now().timestamp()
            print("Step 5 compute_cdist_scores_rowwise timestamp", start_timestamp, flush =True)
            df = self.matcher.compute_cdist_scores_rowwise(df)
            df2 = pd.concat([df, df_exact_matching], ignore_index=True)
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 5 END to extract time", total_time, flush =True)
            # df2 = self.heading.get_heading(df2,RERA_list,RERA_headings,Agreement_list,Agreement_headings)        
            rename_dict = {
                    "Heading" : "section_name",
                    "Template":"doc1_clause",
                    "Agreement" : "doc2_clause",
                    "Similarity": "status",
                    "Page Num Template": "doc1_page",
                    "Page Num Agreement": "doc2_page",
                }
            
            df12 = df2.rename(columns=rename_dict)   
            
            start_timestamp = datetime.now().timestamp()
            
            print("Step 6 extracting for table timestamp", start_timestamp, flush =True)
            # Step: Process table from input document
            extracted_table = self.table_extract.extract_table_content_difference_for_all_tables(doc1_json_file_path,doc2_json_file_path,doc1_local_pdf_path,doc2_local_pdf_path)
            
            # Response from above method: idx, img, status, difference
            df12 = self.insert_processed_table_in_final_df(df12,extracted_table,doc1_table_placeholder_in_para_list)
            
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 6 END to extract time", total_time, flush =True)
            
            start_timestamp = datetime.now().timestamp()
            print("Step 7 sorting final clauses timestamp", start_timestamp, flush =True)            
            if "clause_id" not in df12.columns:
                # Add clause_id from unmatched_rera or df_exact_matching
                if "clause_id" in df_exact_matching.columns:
                    # If clause_id is in df_exact_matching, merge it into df12
                    df12 = df12.merge(
                        df_exact_matching[["Template", "clause_id"]],
                        how="left",
                        left_on="doc1_clause",
                        right_on="Template"
                    )
                    df12.drop(columns=["Template"], inplace=True)  # Drop the redundant column
                else:
                    # If clause_id is not available, create a placeholder (e.g., based on index)
                    df12["clause_id"] = df12.index

            # Since clause_id is numeric, sort df12 by clause_id using the standard sort
            df12 = df12.sort_values(by="clause_id").reset_index(drop=True)
            final_df = self.sort_by_page_then_clause(df12)
            total_time = datetime.now().timestamp() - start_timestamp
            print("STEP 7 END to extract time", total_time, flush =True)
            
            start_timestamp = datetime.now().timestamp()
        
            final_df = self.mark_clause_when_section_matches(final_df)

            def convert_image_to_base64(image_path):
                with open(image_path, "rb") as img_file:
                    return base64.b64encode(img_file.read()).decode('utf-8')
                
            def get_image_dimensions(image_path):
                with Image.open(image_path) as img:
                    return img.size
            
            def extract_page_number_from_filename(filename):
                """Extract page number from filename using regex."""
                match = re.search(r'page_(\d+)', os.path.basename(filename))
                if match:
                    return int(match.group(1))
                return None
            
            doc1_pages_structured = []
            for img_path in doc1_image_paths:
                try:
                    # Extract actual page number from filename
                    page_num = extract_page_number_from_filename(img_path)
                    if page_num is None:
                        print(f"Warning: Could not extract page number from {img_path}", flush=True)
                        continue
                    
                    # Convert to base64 and get dimensions
                    base64_str = convert_image_to_base64(img_path)
                    image_size = get_image_dimensions(img_path)
                    
                    # Ensure the page number exists in dimensions dictionary
                    if page_num in doc1_page_dimensions:
                        page_dimension = doc1_page_dimensions[page_num]
                    else:
                        print(f"Warning: Page {page_num} not found in doc1_page_dimensions", flush=True)
                        page_dimension = {"width": image_size[0], "height": image_size[1]}
                    
                    # Create structured data with correct page number
                    doc1_pages_structured.append({
                        "page_num": page_num,
                        "base64": base64_str,
                        "page_dimension": page_dimension,
                        "image_size": image_size
                    })
                    
                    print(f"Successfully processed doc1 page {page_num}", flush=True)
                except Exception as e:
                    print(f"Error processing image {img_path}: {str(e)}", flush=True)
            
            # Sort by page number to ensure correct order
            doc1_pages_structured.sort(key=lambda x: x["page_num"])
            
            # Process Document 2 images with proper page tracking
            doc2_pages_structured = []
            for img_path in doc2_image_paths:
                try:
                    # Extract actual page number from filename
                    page_num = extract_page_number_from_filename(img_path)
                    if page_num is None:
                        print(f"Warning: Could not extract page number from {img_path}", flush=True)
                        continue
                    
                    # Convert to base64 and get dimensions
                    base64_str = convert_image_to_base64(img_path)
                    image_size = get_image_dimensions(img_path)
                    
                    # Ensure the page number exists in dimensions dictionary
                    if page_num in doc2_page_dimensions:
                        page_dimension = doc2_page_dimensions[page_num]
                    else:
                        print(f"Warning: Page {page_num} not found in doc2_page_dimensions", flush=True)
                        page_dimension = {"width": image_size[0], "height": image_size[1]}
                    
                    # Create structured data with correct page number
                    doc2_pages_structured.append({
                        "page_num": page_num,
                        "base64": base64_str,
                        "page_dimension": page_dimension,
                        "image_size": image_size
                    })
                    
                    print(f"Successfully processed doc2 page {page_num}", flush=True)
                except Exception as e:
                    print(f"Error processing image {img_path}: {str(e)}", flush=True)
            
            # Sort by page number to ensure correct order
            doc2_pages_structured.sort(key=lambda x: x["page_num"])
            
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
            
    def sort_by_page_then_clause(self,df):
        """
        Sorts the DataFrame so that:
        1) Ascending by page number
        2) Rows with a doc1_clause come first, 
            then rows without a doc1_clause
        3) Ascending by clause_id
        """

        # If doc1_page_num is missing, use doc2_page_num, else doc1_page_num.
        # You can adjust this logic to your specific needs.
        df['page_num'] = df.apply(
            lambda row: row['doc1_page_num'] if pd.notna(row['doc1_page_num']) else row['doc2_page_num'], 
            axis=1
        )
        df['page_num'] = pd.to_numeric(df['page_num'], errors='coerce').fillna(9999999)

        # Create a helper column: 0 if doc1_clause is present/non-empty, else 1
        df['doc1_clause_presence'] = df['doc1_clause'].apply(
            lambda x: 0 if isinstance(x, str) and x.strip() else 1
        )

        # If clause_id is non-numeric or missing, treat it as large so it ends up last
        def convert_clause_id(val):
            # If val looks like 'clause_12', parse out the number
            if isinstance(val, str) and val.lower().startswith("clause_"):
                num_part = val.split("clause_")[-1]
                try:
                    return float(num_part)
                except ValueError:  # Catch only conversion errors
                    return float('inf')

            # If it's already numeric or convertible, return float
            try:
                return float(val)
            except ValueError:  # Catch only conversion errors
                return float('inf')
        
        df['clause_id_numeric'] = df['clause_id'].apply(convert_clause_id)

        # Now perform the multi-column sort in ascending order
        df = df.sort_values(
            by=['page_num', 'doc1_clause_presence', 'clause_id_numeric'], 
            ascending=[True, True, True]
        ).reset_index(drop=True)

        # Cleanup helper columns if needed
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

    def cleanup_file_path(self,file_path):
        if os.path.exists(file_path):
            os.remove(file_path)
    
    def cleanup_images(self, image_paths):
        for img_path in image_paths:
            if os.path.exists(img_path):
                os.remove(img_path)
                
    def insert_processed_table_in_final_df(self, input_df, extracted_tables, doc1_table_placeholder_in_para_list):
        # Insert extracted table images into final_df.
        # Expected columns include:
        #   'doc1_clause', 'doc2_clause', 'status', 'Difference', 'bullets',
        #   'score', 'highlights', 'doc1_image', 'doc2_image'
        
        rows_list = []
        comparison_index = 0
        last_row = None
        # First, add all original rows, initializing the image columns.
        for index, row in input_df.iterrows():
            new_row = row.copy()  # avoid in-place modification
            new_row["doc1_image"] = " "
            new_row["doc2_image"] = " "
            # Convert to dictionary to ensure consistency
            rows_list.append(new_row)
            last_row = new_row
            
         # Create a default empty row if input_df was empty
        if last_row is None:
            # Create a default row with appropriate columns
            default_columns = ["doc1_clause", "doc2_clause", "status", "Difference", 
                            "Bullets", "score", "highlights", "doc1_image", "doc2_image",
                            "doc1_page_num", "doc2_page_num", "section_name", "clause_id"]
            last_row = {col: "" for col in default_columns}
    
        
        # Now, for each extracted table, add new rows based on the status
        for i, table in enumerate(extracted_tables):
            comparison_index = i
            # new_row = last_row.copy()
            if isinstance(last_row, dict):
                new_row = dict(last_row)
            else:
                new_row = last_row.copy()
            
            table_status = extracted_tables[comparison_index][2]
            table_status_lower = table_status.lower() if isinstance(table_status, str) else ""
            doc1_page_number = table[5][0] 
            doc2_page_number = table[5][1]
            
            if table_status_lower == "missing":
                # Handle "Missing" status - create two rows
                
                # First row: Original table from doc1 (marked as Missing)
                missing_row = new_row.copy()
                missing_row["doc1_clause"] = "TABLE" + str(comparison_index)
                missing_row["doc2_clause"] = ""  # Empty for doc2
                missing_row["status"] = "Missing"
                missing_row["Bullets"] = ""  # Empty bullets for Missing status
                missing_row["Difference"] = ""  # Empty difference for Missing status
                missing_row["doc1_image"] = extracted_tables[comparison_index][1][0]
                missing_row["doc2_image"] = ""  # Empty for doc2
                missing_row["doc1_page_num"] = doc1_page_number
                missing_row["doc2_page_num"] = ""
                rows_list.append(missing_row)
            elif table_status_lower == "new":
                # Second row: New row for doc2 (marked as New)
                new_row_doc2 = new_row.copy()
                new_row_doc2["doc1_clause"] = ""  # Empty for doc1
                new_row_doc2["doc2_clause"] = "TABLE" + str(comparison_index)
                new_row_doc2["status"] = "NEW"
                new_row_doc2["Bullets"] = ""  # Empty bullets for New status
                new_row_doc2["Difference"] = ""  # Empty difference for New status
                new_row_doc2["doc1_image"] = ""  # Empty for doc1
                new_row_doc2["doc2_image"] = extracted_tables[comparison_index][1][1]
                new_row_doc2["doc1_page_num"] = ""
                new_row_doc2["doc2_page_num"] = doc2_page_number
                rows_list.append(new_row_doc2)
                
            else:
                # Handle other statuses (Different, Matching, etc.)
                new_row["doc1_clause"] = "TABLE" + str(comparison_index)
                new_row["doc2_clause"] = "TABLE" + str(comparison_index)
                new_row["status"] = table_status
                new_row["Bullets"] = extracted_tables[comparison_index][3]
                new_row["Difference"] = extracted_tables[comparison_index][3]                   
                new_row["doc1_image"] = extracted_tables[comparison_index][1][0]
                new_row["doc2_image"] = extracted_tables[comparison_index][1][1]
                new_row["doc1_page_num"] = doc1_page_number
                new_row["doc2_page_num"] = doc2_page_number
                rows_list.append(new_row)
        
        # Create the final DataFrame from a list of dictionaries.
        final_df = pd.DataFrame(rows_list)
        final_df = final_df.reset_index(drop=True)
        return final_df

    # def insert_processed_table_in_final_df(self, input_df, extracted_tables, doc1_table_placeholder_in_para_list):
    #     # Insert extracted table images into final_df.
    #     # Expected columns include:
    #     #   'doc1_clause', 'doc2_clause', 'status', 'Difference', 'bullets',
    #     #   'score', 'highlights', 'doc1_image', 'doc2_image'
        
    #     rows_list = []
    #     comparison_index = 0
    #     last_row = None
    #     # First, add all original rows, initializing the image columns.
    #     for index, row in input_df.iterrows():
    #         new_row = row.copy()  # avoid in-place modification
    #         new_row["doc1_image"] = " "
    #         new_row["doc2_image"] = " "
    #         # Convert to dictionary to ensure consistency
    #         rows_list.append(new_row)
    #         last_row = new_row
        
    #     # Now, for each extracted table, add two new rows:
    #     # one for the doc1 image and one for the doc2 image.
    #     for i, table in enumerate(extracted_tables):
    #         comparison_index = i
    #         new_row = last_row.copy()
    #         print("extracted_tables[comparison_index][2]...",extracted_tables[comparison_index][2],flush=True)
    #         print("extracted_tables[comparison_index][3]...",extracted_tables[comparison_index][3],flush=True)
    #         # table tuple structure: (idx, (doc1_image, doc2_image), status, difference/bullets)
    #         new_row["doc1_clause"] = "TABLE" + str(comparison_index)
    #         new_row["doc2_clause"] = "TABLE" + str(comparison_index)
    #         new_row["status"] = extracted_tables[comparison_index][2]
    #         new_row["Bullets"] = extracted_tables[comparison_index][3]
    #         new_row["Difference"] = extracted_tables[comparison_index][3]
    #         new_row["doc1_image"] = extracted_tables[comparison_index][1][0]
    #         new_row["doc2_image"] = extracted_tables[comparison_index][1][1]
    #         rows_list.append(new_row)
    #         print("adding new row..............",rows_list, flush=True)
        
    #     # Create the final DataFrame from a list of dictionaries.
    #     final_df = pd.DataFrame(rows_list)
    #     final_df = final_df.reset_index(drop=True)
    #     print(final_df, flush=True)
    #     final_df.to_csv("final_df.csv", index=False)
    #     return final_df


    def generate_excel_base64(self, df12: pd.DataFrame, doc1_name: str, doc2_name: str) -> str:
        """
        Generates a base64-encoded Excel file from the provided DataFrame.
        Ensures strict preservation of original clause order.
        """
        try:
            df_excel = self._prepare_dataframe(df12, doc1_name, doc2_name)
            excel_base64 = self._export_to_excel(df_excel, doc1_name, doc2_name)
            logging.info("Excel file successfully encoded to base64.")
            return excel_base64
        except Exception as e:
            logging.error(f"Failed to generate Excel base64: {e}")
            raise e

    def _prepare_dataframe(self, df12: pd.DataFrame, doc1_name: str, doc2_name: str) -> pd.DataFrame:
        """
        Prepares the DataFrame for export with strict clause order preservation.
        Also preserves image columns for later processing and ensures doc1_page_num is present.
        """
        # 2. Work on a copy of the DataFrame
        df_excel = df12.copy()

        # 3. Rename columns using a mapping (only for existing columns)
        excel_columns = {
            'doc1_clause': f'Document 1 ({doc1_name})',
            'doc2_clause': f'Document 2 ({doc2_name})',
            'status': 'Status',
            'section_name': 'Section Name',
            'Difference': 'Difference',
            'bullets': 'Bullets',
            'score': 'String Matching Score(%)',
            'highlights': 'Highlights',
            'doc1_clause_type' : 'Clause Type'
        }
        existing_columns = {col: excel_columns[col] for col in df_excel.columns if col in excel_columns}
        df_excel = df_excel.rename(columns=existing_columns)
        
        # Remove duplicate columns if any (e.g. multiple 'Bullets' columns)
        df_excel = df_excel.loc[:, ~df_excel.columns.duplicated()]

        # 5. Prepare for custom sorting while preserving original order
        def extract_clause_num(val):
            if isinstance(val, str) and val.startswith("clause_"):
                try:
                    return int(val.replace("clause_", ""))
                except ValueError:
                    return float('inf')
            return float('inf')

        # Add an original index to maintain exact original order within each section
        df_excel['_original_index'] = range(len(df_excel))

        if 'clause_id' in df_excel.columns:
            df_excel['clause_num'] = df_excel['clause_id'].apply(extract_clause_num)
        else:
            df_excel['clause_num'] = float('inf')
            
        df_excel['doc1_page_num'] = df_excel.apply(
                lambda row: row['doc1_page_num'] if str(row['doc1_page_num']).strip() else row['doc2_page_num'],
                axis=1
            )
        # 6. Sort while strictly maintaining original order
        # First by clause_num, then by original index to preserve exact original sequence
        df_excel = df_excel.sort_values(by=['doc1_page_num','clause_num', '_original_index'])

        if 'doc2_clause_type' in df_excel.columns:
            df_excel["Clause Type"] = df_excel.apply(
                lambda row: row["doc2_clause_type"] 
                    if isinstance(row["Status"], str) and row["Status"].strip().lower() == "new" 
                    else row["Clause Type"],
                axis=1
            )
        
        # 7. Drop helper columns, but keep doc1_image and doc2_image
        columns_to_drop = ["clause_id", 'doc1_page', 'doc2_page', 'clause_num', '_original_index',
                        'doc2_bb', 'doc1_bb', 'Difference', 'highlights', 'Highlights','doc2_clause_type']
        df_excel = df_excel.drop(columns=[col for col in columns_to_drop if col in df_excel.columns], errors='ignore')

        # 8. Convert complex data types to strings (and flatten pandas Series)
        def convert_val(x):
            if isinstance(x, pd.Series):
                # Join the values of the Series into a comma-separated string
                return ', '.join(x.astype(str))
            elif isinstance(x, (list, dict, tuple)):
                return str(x)
            return x

        for column in df_excel.columns:
            if column not in ['doc1_image', 'doc2_image']:  # Skip image columns
                df_excel[column] = df_excel[column].apply(convert_val)

        return df_excel

    def _export_to_excel(self, df_excel: pd.DataFrame, doc1_name: str, doc2_name: str) -> str:
        """
        Exports the prepared DataFrame to an Excel file with doc1_page_num as the first column.
        Handles embedding images from base64 data in doc1_image and doc2_image columns.
        Merges cells in doc1_page_num column based on page number.
        """
        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine='xlsxwriter',
                        engine_kwargs={'options': {'strings_to_urls': False}}) as writer:
            
            # Create a working copy of the DataFrame for Excel export
            export_df = df_excel.copy()
            
            # Check if we have image columns
            has_doc1_image = 'doc1_image' in export_df.columns
            has_doc2_image = 'doc2_image' in export_df.columns
            
            # Remove image columns from export_df as we'll handle them separately
            if has_doc1_image:
                doc1_images = export_df['doc1_image'].copy()
                export_df = export_df.drop(columns=['doc1_image'])
            
            if has_doc2_image:
                doc2_images = export_df['doc2_image'].copy()
                export_df = export_df.drop(columns=['doc2_image'])
            
            # Define desired column order with doc1_page_num as the first column
            desired_order = [
                'doc1_page_num',
                'Section Name', 
                f'Document 1 ({doc1_name})', 
                f'Document 2 ({doc2_name})', 
                'Status', 
                'Bullets', 
                'String Matching Score(%)', 
                'doc2_page_num'
            ]
            
            # Filter the desired columns to only those present in the DataFrame
            existing_desired = [col for col in desired_order if col in export_df.columns]
            
            # Add any remaining columns at the end
            remaining_columns = [col for col in export_df.columns if col not in existing_desired]
            ordered_columns = existing_desired + remaining_columns
            
            # Reorder the DataFrame columns
            export_df = export_df[ordered_columns]
            
            # Write the DataFrame starting after two header rows (document names)
            export_df.to_excel(writer, index=False, startrow=2, sheet_name='Comparison')
            workbook = writer.book
            worksheet = writer.sheets['Comparison']

            # Set column widths
            column_widths = {
                'doc1_page_num': 15,
                'Section Name': 25,
                f'Document 1 ({doc1_name})': 60,
                f'Document 2 ({doc2_name})': 60,
                'Status': 15,
                'Difference': 40,
                'Bullets': 40,
                'String Matching Score(%)': 60,
                'Highlights': 40,
                'doc2_page_num': 15
            }

            # Define formatting styles
            merge_format = workbook.add_format({
                'align': 'center',
                'valign': 'vcenter',
                'bold': True,
                'border': 1,
                'text_wrap': True
            })
            doc_format = workbook.add_format({'bold': True, 'font_size': 12})
            header_format = workbook.add_format({
                'bold': True,
                'border': 1,
                'bg_color': '#D9E1F2',
                'text_wrap': True,
                'valign': 'top',
                'align': 'center'
            })
            text_format = workbook.add_format({
                'text_wrap': True,
                'valign': 'top',
                'align': 'left',
                'border': 1
            })
            number_format = workbook.add_format({
                'valign': 'top',
                'align': 'center',
                'border': 1
            })
            status_format = workbook.add_format({
                'valign': 'top',
                'align': 'center',
                'border': 1,
                'text_wrap': True
            })

            # Add document name rows as extra header rows
            num_columns = len(export_df.columns)
            worksheet.merge_range(0, 0, 0, num_columns - 1, f'Document 1: {doc1_name}', doc_format)
            worksheet.merge_range(1, 0, 1, num_columns - 1, f'Document 2: {doc2_name}', doc_format)

            # Set column widths and write header row (row index 2)
            for col_idx, column in enumerate(export_df.columns):
                width = column_widths.get(column, 20)
                worksheet.set_column(col_idx, col_idx, width)
                worksheet.write(2, col_idx, column, header_format)

            # Find indices for image embedding
            doc1_col_idx = None
            doc2_col_idx = None
            
            for col_idx, column in enumerate(export_df.columns):
                if column == f'Document 1 ({doc1_name})':
                    doc1_col_idx = col_idx
                elif column == f'Document 2 ({doc2_name})':
                    doc2_col_idx = col_idx

            # Write data cells with proper formatting and adjust row heights
            for row_idx in range(len(export_df)):
                excel_row = row_idx + 3  # data rows start after 3 header rows
                max_lines = 1  # track max lines in the row for height adjustment
                
                # Check if we need to insert images for this row
                has_doc1_img_data = has_doc1_image and row_idx < len(doc1_images) and not pd.isna(doc1_images.iloc[row_idx]) 
                has_doc2_img_data = has_doc2_image and row_idx < len(doc2_images) and not pd.isna(doc2_images.iloc[row_idx])
                
                # First pass: calculate maximum lines needed for the row
                for col_idx, column in enumerate(export_df.columns):
                    cell_value = export_df.iloc[row_idx][column]
                    if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                        cell_value = str(cell_value)
                    if isinstance(cell_value, str):
                        col_width = column_widths.get(column, 20)
                        explicit_newlines = cell_value.count('\n') + 1
                        wrapped_lines = max(1, len(cell_value) / col_width)
                        estimated_lines = max(explicit_newlines, wrapped_lines)
                        max_lines = max(max_lines, estimated_lines)
                        if len(cell_value) > 500:
                            max_lines = max(max_lines * 1.2, max_lines + 2)
                            
                # If we have images, make sure row is tall enough
                if has_doc1_img_data or has_doc2_img_data:
                    max_lines = max(max_lines, 15)  # Minimum height for image rows

                # Second pass: write each cell with proper formatting
                for col_idx, column in enumerate(export_df.columns):
                    # Special handling for document columns that might need images
                    if col_idx == doc1_col_idx and has_doc1_img_data:
                        try:
                            # Get the base64 image data
                            img_data = doc1_images.iloc[row_idx]
                            if isinstance(img_data, str) and img_data.strip():
                                # Convert base64 to image and insert into the cell
                                image_data = base64.b64decode(img_data)
                                image_buffer = io.BytesIO(image_data)
                                worksheet.insert_image(excel_row, col_idx, 'image.png', 
                                                    {'image_data': image_buffer, 'x_scale': 0.5, 'y_scale': 0.5})
                                # Skip the standard cell writing - we've inserted an image
                                continue
                        except Exception as e:
                            logging.warning(f"Failed to insert doc1 image: {e}")
                            # Fall back to normal text handling
                    
                    elif col_idx == doc2_col_idx and has_doc2_img_data:
                        try:
                            # Get the base64 image data
                            img_data = doc2_images.iloc[row_idx]
                            if isinstance(img_data, str) and img_data.strip():
                                # Convert base64 to image and insert into the cell
                                image_data = base64.b64decode(img_data)
                                image_buffer = io.BytesIO(image_data)
                                worksheet.insert_image(excel_row, col_idx, 'image.png', 
                                                    {'image_data': image_buffer, 'x_scale': 0.5, 'y_scale': 0.5})
                                # Skip the standard cell writing - we've inserted an image
                                continue
                        except Exception as e:
                            logging.warning(f"Failed to insert doc2 image: {e}")
                            # Fall back to normal text handling
                    
                    # Standard cell handling
                    cell_value = export_df.iloc[row_idx][column]
                    if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                        cell_value = str(cell_value)
                        
                    if pd.isna(cell_value):
                        worksheet.write_blank(excel_row, col_idx, None, text_format)
                    elif column in ['doc1_page_num', 'doc2_page_num']:
                        # Ensure page number columns are centered
                        try:
                            num_value = float(cell_value)
                            worksheet.write_number(excel_row, col_idx, num_value, number_format)
                        except (ValueError, TypeError):
                            worksheet.write_string(excel_row, col_idx, str(cell_value), text_format)
                    elif column.lower() == 'string matching score(%)':
                        try:
                            num_value = float(cell_value)
                            worksheet.write_number(excel_row, col_idx, num_value, number_format)
                        except (ValueError, TypeError):
                            worksheet.write_string(excel_row, col_idx, str(cell_value), text_format)
                    elif isinstance(cell_value, (int, float)):
                        worksheet.write_number(excel_row, col_idx, float(cell_value), number_format)
                    elif column == 'Status':
                        worksheet.write_string(excel_row, col_idx, str(cell_value), status_format)
                    else:
                        worksheet.write_string(excel_row, col_idx, str(cell_value), text_format)

                # Set row height based on content and images
                row_height = min(max(30, max_lines * 18), 600)
                if max_lines > 10:
                    row_height += 20
                if has_doc1_img_data or has_doc2_img_data:
                    row_height = max(row_height, 120)  # Minimum height for rows with images
                worksheet.set_row(excel_row, row_height)

            # Merge cells in the 'doc1_page_num' column for consecutive rows with the same value
            if "doc1_page_num" in export_df.columns:
                page_column_index = export_df.columns.get_loc('doc1_page_num')
                current_row = 3  # data rows start at row 3
                current_page = None
                merge_start = None

                for row_idx in range(len(export_df)):
                    page_num = export_df.iloc[row_idx]['doc1_page_num']
                    # Handle various data types and NaN values
                    if pd.isna(page_num):
                        page_num = ""
                    if not isinstance(page_num, str):
                        page_num = str(page_num)

                    if page_num != current_page:
                        # If we have a previous merge group, close it
                        if current_page is not None and merge_start is not None:
                            if merge_start < current_row - 1:
                                # Only merge if there are multiple rows
                                worksheet.merge_range(merge_start, page_column_index, 
                                                    current_row - 1, page_column_index, 
                                                    "Page " + current_page if current_page.isdigit() else current_page, 
                                                    merge_format)
                            else:
                                # Single row, just write without merging
                                worksheet.write(merge_start, page_column_index, 
                                                "Page " + current_page if current_page.isdigit() else current_page, 
                                                merge_format)

                        # Reset for new page number
                        current_page = page_num
                        merge_start = current_row

                    current_row += 1

                # Handle the last page number group
                if current_page is not None and merge_start is not None:
                    if merge_start < current_row - 1:
                        worksheet.merge_range(merge_start, page_column_index, 
                                            current_row - 1, page_column_index, 
                                            "Page " + current_page if current_page.isdigit() else current_page, 
                                            merge_format)
                    else:
                        worksheet.write(merge_start, page_column_index, 
                                        "Page " + current_page if current_page.isdigit() else current_page, 
                                        merge_format)

            # Freeze the top three rows (doc names and header)
            worksheet.freeze_panes(3, 0)

        # Return the Excel file as a base64-encoded string
        return base64.b64encode(excel_buffer.getvalue()).decode('utf-8')

    def convert_pdf_to_images_base64(self,pdf_path):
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
            
    def get_image_base(self, pdf_path):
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

    def response_structure(self: "Comparedoc", result: list, doc1_id: str, doc2_id: str, doc1_name: str, doc2_name: str, excel_base64: dict,cfg,textdb,pages_base64):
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

                mapped_status = item.get("status", "").upper()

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
          
                # dpi = 96
                # def convert_bb_to_dpi(bbox, dpi_value):
                #     return [coord * dpi_value for coord in bbox]

                # # Convert the bounding box coordinates
                # doc1_bb = convert_bb_to_dpi(doc1_bb, dpi)
                # doc2_bb = convert_bb_to_dpi(doc2_bb, dpi)
                                    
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
                    "bullets": item.get("Bullets", ""),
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

        except Exception as e:
            # Log the error and return an error response with a valid tuple
            logging.error("Error in response_structure: " + str(e))
            return jsonify({"status": "ERROR", "message": str(e)}), 500
