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
    "PARTIAL": "PARTIAL_MATCHING",
    "MISSING": "MISSING",
    "NOT PRESENT": "MISSING",
    "NEW": "NEW",
    "ADDITIONAL": "NEW",
    "DIFFERENT" : "MISSING"
}

class Comparedoc(DZCommand):
    def __init__(self):
        pass
    def parse_clause_num(self, x):
        """
        Robust method to extract clause number from various input types.
        Handles NaN, lists, dictionaries, strings, and other potential inputs.
        
        Returns a large number for unparseable inputs to ensure consistent sorting.
        """
        # Handle NaN values first
        if pd.isna(x):
            return 9999999

        # Recursive flattening for nested lists
        def flatten(item):
            if isinstance(item, list):
                return flatten(item[0]) if item else 9999999
            return item

        x = flatten(x)

        # Extract clause number from different input types
        if isinstance(x, dict):
            # Check for clause_id in metadata or direct dict
            return x.get('clause_id', 9999999)
        
        if isinstance(x, int):
            return x
        
        # Convert to string safely
        try:
            x_str = str(x)
        except Exception:
            return 9999999

        # Try extracting clause number from string
        try:
            # Handle 'clause_X' format
            if x_str.startswith("clause_"):
                num_str = x_str.replace("clause_", "")
                if num_str.isdigit():
                    return int(num_str)
            
            # Try direct digit extraction
            if x_str.isdigit():
                return int(x_str)
        except Exception:
            pass

        # Fallback for unrecognized inputs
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
            matching_list, matched_ids,df = self.matcher.match_retrieval_clauses(unmatched_rera,unmatched_agreement)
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
        Generates a base64-encoded Excel file from the provided DataFrame.
        The process includes:
        - Mapping status values
        - Renaming and reordering columns
        - Sorting rows based on clause numbers and section order
        - Converting complex data types to strings
        - Exporting to Excel with custom formatting, merged cells for repeated section names,
            extra document name header rows, and freeze panes.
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
        Prepares the DataFrame for export:
        1. Maps status values using self.map_status.
        2. Renames columns (only those that exist).
        3. Moves 'Section Name' to the first column.
        4. Creates helper columns for custom sorting based on clause_id.
        5. Sorts the DataFrame and drops helper columns.
        6. Converts list/dict/tuple types to strings.
        """
        # 1. Map status column
        df12['status'] = df12['status'].apply(self.map_status)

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
            'score': 'Score',  # original is lowercase
            'highlights': 'Highlights'
        }
        existing_columns = {col: excel_columns[col] for col in df_excel.columns if col in excel_columns}
        df_excel = df_excel.rename(columns=existing_columns)
        print(f"DataFrame columns after rename: {df_excel.columns.tolist()}", flush=True)

        # 4. Move 'Section Name' to the first column if it exists
        if 'Section Name' in df_excel.columns:
            cols = ['Section Name'] + [col for col in df_excel.columns if col != 'Section Name']
            df_excel = df_excel[cols]

        # 5. Prepare for custom sorting using clause numbers
        def extract_clause_num(val):
            if isinstance(val, str) and val.startswith("clause_"):
                try:
                    return int(val.replace("clause_", ""))
                except ValueError:
                    return 999999
            return 999999

        if 'clause_id' in df_excel.columns:
            df_excel['clause_num'] = df_excel['clause_id'].apply(extract_clause_num)
        else:
            df_excel['clause_num'] = 999999

        # Compute minimum clause per section for sorting purposes
        if 'Section Name' in df_excel.columns:
            df_excel['min_clause'] = df_excel.groupby('Section Name')['clause_num'].transform('min')
        else:
            df_excel['min_clause'] = 999999

        # 6. Sort and reset index
        df_excel = df_excel.sort_values(by=["min_clause", "clause_num"]).reset_index(drop=True)

        # 7. Drop helper and unnecessary columns
        columns_to_drop = ["clause_id", 'doc1_page', 'doc2_page', 'clause_num', 'min_clause']
        df_excel = df_excel.drop(columns=[col for col in columns_to_drop if col in df_excel.columns], errors='ignore')
        print(f"Columns in df_excel after processing: {df_excel.columns.tolist()}", flush=True)

        # 8. Convert complex data types to strings
        for column in df_excel.columns:
            df_excel[column] = df_excel[column].apply(
                lambda x: str(x) if isinstance(x, (list, dict, tuple)) else x
            )
        return df_excel


    def _export_to_excel(self, df_excel: pd.DataFrame, doc1_name: str, doc2_name: str) -> str:
        """
        Exports the prepared DataFrame to an Excel file:
        - Writes document names in the first two rows.
        - Applies header formatting and sets column widths.
        - Writes and formats each data cell, adjusting row heights.
        - Merges cells in the 'Section Name' column for consecutive identical values.
        - Applies freeze panes and returns the file as a base64-encoded string.
        """
        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine='xlsxwriter',
                            engine_kwargs={'options': {'strings_to_urls': False}}) as writer:
            # Write the DataFrame starting after two header rows (document names)
            df_excel.to_excel(writer, index=False, startrow=2, sheet_name='Comparison')
            workbook = writer.book
            worksheet = writer.sheets['Comparison']

            # Set column widths
            column_widths = {
                'Section Name': 25,
                f'Document 1 ({doc1_name})': 60,
                f'Document 2 ({doc2_name})': 60,
                'Status': 15,
                'Difference': 40,
                'Bullets': 40,
                'Score': 10,
                'Highlights': 40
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
            num_columns = len(df_excel.columns)
            worksheet.merge_range(0, 0, 0, num_columns - 1, f'Document 1: {doc1_name}', doc_format)
            worksheet.merge_range(1, 0, 1, num_columns - 1, f'Document 2: {doc2_name}', doc_format)

            # Set column widths and write header row (row index 2)
            for col_idx, column in enumerate(df_excel.columns):
                width = column_widths.get(column, 20)
                worksheet.set_column(col_idx, col_idx, width)
                worksheet.write(2, col_idx, column, header_format)

            # Write data cells with proper formatting and adjust row heights
            for row_idx in range(len(df_excel)):
                excel_row = row_idx + 3  # data rows start after 3 header rows
                max_lines = 1  # track max lines in the row for height adjustment

                # First pass: calculate maximum lines needed for the row
                for col_idx, column in enumerate(df_excel.columns):
                    cell_value = df_excel.iloc[row_idx][column]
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

                # Second pass: write each cell with proper formatting
                for col_idx, column in enumerate(df_excel.columns):
                    cell_value = df_excel.iloc[row_idx][column]
                    if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                        cell_value = str(cell_value)
                    if pd.isna(cell_value):
                        worksheet.write_blank(excel_row, col_idx, None, text_format)
                    elif column.lower() == 'score':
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

                row_height = min(max(30, max_lines * 18), 600)
                if max_lines > 10:
                    row_height += 20
                worksheet.set_row(excel_row, row_height)

            # Merge cells in the 'Section Name' column for consecutive rows with the same value
            if "Section Name" in df_excel.columns:
                section_column_index = df_excel.columns.get_loc('Section Name')
                current_row = 3  # data rows start at row 3
                current_section = None
                merge_start = None

                for row_idx in range(len(df_excel)):
                    section_name = df_excel.iloc[row_idx]['Section Name']
                    if pd.isna(section_name):
                        section_name = ""
                    if not isinstance(section_name, str):
                        section_name = str(section_name)

                    if section_name != current_section:
                        if current_section is not None and merge_start is not None and merge_start < current_row - 1:
                            worksheet.merge_range(merge_start, section_column_index, current_row - 1,
                                                section_column_index, current_section, merge_format)
                        elif current_section is not None:
                            worksheet.write(merge_start, section_column_index, current_section, merge_format)
                        current_section = section_name
                        merge_start = current_row
                    current_row += 1

                # Merge last section group if needed
                if current_section is not None and merge_start is not None and merge_start < current_row - 1:
                    worksheet.merge_range(merge_start, section_column_index, current_row - 1,
                                        section_column_index, current_section, merge_format)
                elif current_section is not None:
                    worksheet.write(merge_start, section_column_index, current_section, merge_format)

            # Freeze the top three rows (doc names and header)
            worksheet.freeze_panes(3, 0)

        # Return the Excel file as a base64-encoded string
        return base64.b64encode(excel_buffer.getvalue()).decode('utf-8')

        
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

