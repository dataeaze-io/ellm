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
import uuid
from threading import Thread
from backend.core.handler import (
    clause_extractor_handler
)
from backend.utils.timer import Timer
from backend.non_functional_block.doc_comparator.clause_matcher import ClauseMatcher
from backend.non_functional_block.doc_comparator.clause_comparator import ClauseComparator
from backend.non_functional_block.doc_comparator.clause_heading import AddHeader
from backend.non_functional_block.doc_comparator.doc_compare_handler import CompareDocHandler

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
        pass
    def parse_clause_num(self,x):
        """
        Attempt to extract the integer from strings like 'clause_10'.
        If parsing fails or the value is NaN, return a large number
        so those rows get sorted to the end.
        """
        if pd.isna(x):
            return 9999999  # Big number to push NaNs to the end
        
        if isinstance(x, str) and x.startswith("clause_"):
            # Remove 'clause_' prefix
            num_str = x.replace("clause_", "")
            # If the suffix is purely digits, parse it
            if num_str.isdigit():
                return int(num_str)
        
        # Fallback for anything else that doesn't match 'clause_###'
        return 9999999



            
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
                lob = self.session.get("topics")
                if not lob:
                    lob = "RBI"
                self.text_db = kwargs["text_db"]
                self.audit = kwargs["audit"]
                files = kwargs["files"]
                result_dir = self.upload_cfg['LOCALSTORE']["DOCCOMPARE_FOLDER_RESULT"]
                os.makedirs(result_dir, exist_ok=True)
                self.matcher = ClauseMatcher(generator=self.generator)
                self.comparator = ClauseComparator(generator=self.generator)
                self.heading = AddHeader(generator=self.generator)
                self.handler = CompareDocHandler(text_db=self.text_db,comparedoc_obj=self)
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
                self.audit.audit_access(
                        {
                            "document_id": [doc1_id, doc2_id],  # Include both document IDs as a list
                            "subject": f"{doc1_name}, {doc2_name}",  # Include both document names
                        },
                        use_function_name_as_class_name=False
                    )
                
                existing_result = self.handler.get_result(doc1_id,doc2_id)
                print("existing result:",existing_result,flush=True)
                if existing_result:
                    print("Comparison result found in the database. Returning existing result.",flush=True)
                    return jsonify(existing_result), 200
                
                task_id = str(uuid.uuid4())
                logging.info(f"Created new comparison task with ID: {task_id}")
                logging.info("Comparison result not found in the database. Proceeding with comparison.")
                result = {}
                logging.info(f"LOB Value: {lob}")
                self.text_db.create_comparedoc_entry(task_id,username,lob,doc1_name,doc2_name,doc1_id, doc2_id,result,'Processing')
                logging.info(f"Created new comparison task with ID: {task_id}")
                
                response = jsonify({"message": "Document comparison accepted. You will be notified when the processing is complete.","taskID":task_id})
                process_thread = Thread(
                target=self.process_comparison,
                args=(username,lob, file1, file2, doc1_id, doc2_id, doc1_name, doc2_name, result_dir, task_id)
                )
                process_thread.start()
                logging.info(f"Background thread started for task: {task_id}")

                return response, 202
        except Exception:
            logging.error("Error in document comparison run method")
            return jsonify({"error": "An unexpected error occurred."}), 500
        
    def process_comparison(self: "Comparedoc", username:str,lob:str,file1: str, file2: str, doc1_id: str, doc2_id: str, doc1_name: str, doc2_name: str, result_dir: str, task_id: str) -> None:
        """
        Process the comparison of two documents in the background.
        """
        try:
            handler1 = clause_extractor_handler(file1, self.generator, result_dir)
            RERA_list, RERA_headings, clause_id = handler1.extract_clauses()

            handler2 = clause_extractor_handler(file2, self.generator, result_dir)
            Agreement_list, Agreement_headings, _ = handler2.extract_clauses()
    
            df_exact_matching, unmatched_rera, unmatched_agreement = self.matcher.rapidfuzz_match_clauses(
                RERA_list=RERA_list,
                RERA_headings =RERA_headings,
                Agreement_list=Agreement_list,
                Agreement_headings=Agreement_headings,
                clause_id = clause_id
            )
            matching_list, matched_ids,df = self.matcher.model_clause_matcher(unmatched_rera,unmatched_agreement)
            df = self.comparator.get_differences(df,matched_ids,unmatched_agreement)
            df = self.matcher.compute_cdist_scores_rowwise(df)
            df2 = pd.concat([df, df_exact_matching], ignore_index=True)
            df2 = self.heading.get_heading(df2,RERA_list,RERA_headings,Agreement_list,Agreement_headings)        
            rename_dict = {
                    "Heading" : "section_name",
                    "Template":"doc1_clause",
                    "Agreement" : "doc2_clause",
                    "Similarity": "status",
                    "Page Num Template": "doc1_page",
                    "Page Num Agreement": "doc2_page",
                    
                }
            
            df12 = df2.rename(columns=rename_dict)   
            # Ensure clause_id is in df12
            if "clause_id" not in df12.columns:
                # Add clause_id from unmatched_rera or df_exact_matching
                if "clause_id" in df_exact_matching.columns:
                    # If clause_id is in df_exact_matching, merge it into df12
                    df12 = df12.merge(df_exact_matching[["Template", "clause_id"]], how="left", left_on="doc1_clause", right_on="Template")
                    df12.drop(columns=["Template"], inplace=True)  # Drop the redundant column
                else:
                    # If clause_id is not available, create a placeholder (e.g., based on index)
                    df12["clause_id"] = df12.index
            # Sort df12 by clause_id
            # df12 = df12.sort_values(by="clause_id").reset_index(drop=True)
            # Then sort using the custom key function
            df12 = df12.sort_values(
                by="clause_id",
                key=lambda col: col.apply(self.parse_clause_num)
            ).reset_index(drop=True)

            self.text_db.update_comparedoc_status(task_id,username,lob,doc1_name,doc2_name,doc1_id, doc2_id, df12.to_json(),'completed')
            logging.info(f"Background comparison processing complete for task_id: {task_id}")
        except Exception as e:
            logging.error(f"Error in background comparison processing: {str(e)}")
            self.text_db.update_comparedoc_status(task_id, username, lob, doc1_name, doc2_name, doc1_id, doc2_id, {}, 'failed')
        
    def generate_excel_base64(self: "Comparedoc", df12: pd.DataFrame, doc1_name: str, doc2_name: str) -> str:
        """
        Generates a base64-encoded Excel file from the provided DataFrame with standardized status mappings.
        Applies merged cells for the same `section_name`, moves `section_name` to the first column,
        and adds document names as separate rows before headers.
        """
        try:
            # 1. Apply STATUS_MAPPING to the 'status' column
            df12['status'] = df12['status'].apply(self.map_status)

            # 2. Create a copy of the DataFrame to avoid modifying the original
            df_excel = df12.copy()

            # 3. Identify columns to rename
            excel_columns = {
                'doc1_clause': f'Document 1 ({doc1_name})',
                'doc2_clause': f'Document 2 ({doc2_name})',
                'status': 'Status',
                'section_name': 'Section Name',
                'Difference': 'Difference',
                'bullets': 'Bullets',
                'score': 'Score',
                'highlights': 'Highlights'
            }

            # Only rename columns that actually exist in df_excel
            existing_columns = {col: excel_columns[col] for col in df_excel.columns if col in excel_columns}
            df_excel = df_excel.rename(columns=existing_columns)
        
            # 4. Move 'Section Name' to the first column if it exists
            if 'Section Name' in df_excel.columns:
                cols = ['Section Name'] + [col for col in df_excel.columns if col != 'Section Name']
                df_excel = df_excel[cols]

            # 5. Define a custom key function for multi-column sorting
            def parse_for_sort(col: pd.Series) -> pd.Series:
                """
                Sort key for each column in 'by=[...]':
                - For 'Section Name': extract leading integer (e.g. "10. Audit..." -> 10).
                - For 'clause_id': extract the integer after "clause_" (e.g. "clause_10" -> 10).
                - Otherwise: return as-is (no transformation).
                """
                if col.name == "Section Name":
                    def get_section_num(val):
                        if pd.isna(val):
                            return 999999
                        # Regex to capture leading digits before any text
                        match = re.match(r'^(\d+)', str(val).strip())
                        if match:
                            return int(match.group(1))
                        return 999999
                    return col.apply(get_section_num)

                elif col.name == "clause_id":
                    def get_clause_num(val):
                        if pd.isna(val):
                            return 999999
                        if isinstance(val, str) and val.startswith("clause_"):
                            num_str = val.replace("clause_", "")
                            if num_str.isdigit():
                                return int(num_str)
                        return 999999
                    return col.apply(get_clause_num)

                # For any other column, no special sorting
                return col

            # 6. Sort first by Section Name (numerically), then by numeric part of clause_id
            if "Section Name" in df_excel.columns and "clause_id" in df_excel.columns:
                df_excel = df_excel.sort_values(
                    by=["Section Name", "clause_id"],
                    key=parse_for_sort
                ).reset_index(drop=True)
            elif "Section Name" in df_excel.columns:
                # Fallback: sort just by Section Name
                df_excel.sort_values(by="Section Name", inplace=True)

            print(f"Columns in df_excel after renaming and reordering: {df_excel.columns.tolist()}", flush=True)
            df_excel.drop(columns=["clause_id",'doc1_page','doc2_page'],inplace=True)
            # 7. Export DataFrame to Excel with merged cells and extra header rows
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
                df_excel.to_excel(writer, index=False, startrow=2, sheet_name='Comparison')

                # Get workbook and worksheet objects
                workbook = writer.book
                worksheet = writer.sheets['Comparison']

                # Define formatting
                merge_format = workbook.add_format({
                    'align': 'center',
                    'valign': 'vcenter',
                    'bold': True,
                    'border': 1
                })
                doc_format = workbook.add_format({'bold': True, 'font_size': 12})

                # 8. Add document names as additional rows before headers
                worksheet.write(0, 0, f'Document 1: {doc1_name}', doc_format)
                worksheet.write(1, 0, f'Document 2: {doc2_name}', doc_format)

                # 9. Merge cells for consecutive identical 'Section Name' values
                if "Section Name" in df_excel.columns:
                    section_column_index = df_excel.columns.get_loc('Section Name')
                    row_start = 3  # Adjust for two extra rows + header row
                    prev_section = None

                    for row in range(len(df_excel)):
                        current_section = df_excel.iloc[row]['Section Name']
                        if current_section == prev_section:
                            continue
                        else:
                            # Find how many rows this section spans
                            section_rows = df_excel[df_excel['Section Name'] == current_section].shape[0]
                            if section_rows > 1:
                                worksheet.merge_range(
                                    row_start,
                                    section_column_index,
                                    row_start + section_rows - 1,
                                    section_column_index,
                                    current_section,
                                    merge_format
                                )
                            row_start += section_rows
                            prev_section = current_section
            # 10. Encode Excel file to base64
            excel_base64 = base64.b64encode(excel_buffer.getvalue()).decode('utf-8')
            logging.info("Excel file successfully encoded to base64.")
            return excel_base64

        except Exception as e:
            logging.error(f"Failed to generate Excel base64: {e}")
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
        for i, item in enumerate(result):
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
                "doc2_clause": item.get("doc2_clause", ""),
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

