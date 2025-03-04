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
from backend.core.handler import (
    clause_extractor_handler
)
from backend.utils.timer import Timer
from backend.non_functional_block.doc_comparator.clause_matcher import ClauseMatcher
from backend.non_functional_block.doc_comparator.clause_comparator import ClauseComparator
from backend.non_functional_block.doc_comparator.clause_heading import AddHeader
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
        Method to get the result of Comparission of the Documents.
        """
        with Timer("Comparedoc.run"):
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
            self.matcher = ClauseMatcher(generator=self.generator)
            self.comparator = ClauseComparator(generator=self.generator)
            self.heading = AddHeader(generator=self.generator)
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
            
            RERA_list, RERA_headings, clause_id = [], [], []
            Agreement_list, Agreement_headings, _ = [], [], []

            self.audit.audit_access(
                {
                    "document_id": [
                        {"document1_id": doc1_id},
                        {"document2_id": doc2_id}
                    ],  
                    "subject": [
                        {"document1_name": doc1_name},
                        {"document2_name": doc2_name}
                    ]
                },
                use_function_name_as_class_name=False
            )
                        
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
            try:
                excel_base64 = self.generate_excel_base64(df12, doc1_name, doc2_name)
                logging.info("Excel base64 successfully generated.")
            except Exception as e:
                logging.error(f"Failed to generate Excel base64: {e}")
                return jsonify({"status": "FAILURE", "message": "Excel generation failed."}), 500
            json_result = df12.to_dict(orient='records')
            structure_response = self.response_structure(json_result,doc1_id,doc2_id,doc1_name,doc2_name,excel_base64=excel_base64 )
            if structure_response.get("status") == "FAILURE":
                    return jsonify(structure_response), 400  # Or an appropriate error code

            return jsonify(structure_response), 200 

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
                'score': 'Score',  # This is lowercase in the original DataFrame
                'highlights': 'Highlights'
            }

            # Only rename columns that actually exist in df_excel
            existing_columns = {col: excel_columns[col] for col in df_excel.columns if col in excel_columns}
            df_excel = df_excel.rename(columns=existing_columns)
            
            # Print column names for debugging
            print(f"DataFrame columns after rename: {df_excel.columns.tolist()}", flush=True)
        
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
            
            # Drop unnecessary columns
            columns_to_drop = ["clause_id", 'doc1_page', 'doc2_page']
            df_excel = df_excel.drop(columns=[col for col in columns_to_drop if col in df_excel.columns], errors='ignore')
            
            # Convert complex data types (lists, dicts) to strings
            for column in df_excel.columns:
                df_excel[column] = df_excel[column].apply(
                    lambda x: str(x) if isinstance(x, (list, dict, tuple)) else x
                )
            
            # 7. Export DataFrame to Excel with merged cells and extra header rows
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='xlsxwriter', engine_kwargs={'options': {'strings_to_urls': False}}) as writer:
                # Write the DataFrame to Excel
                df_excel.to_excel(writer, index=False, startrow=2, sheet_name='Comparison')

                # Get workbook and worksheet objects
                workbook = writer.book
                worksheet = writer.sheets['Comparison']
                
                # Define column widths based on content type (adjust as needed)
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
                
                # Define formatting
                merge_format = workbook.add_format({
                    'align': 'center',
                    'valign': 'vcenter',
                    'bold': True,
                    'border': 1,
                    'text_wrap': True
                })
                
                doc_format = workbook.add_format({
                    'bold': True, 
                    'font_size': 12
                })
                
                # Define header format
                header_format = workbook.add_format({
                    'bold': True,
                    'border': 1,
                    'bg_color': '#D9E1F2',
                    'text_wrap': True,
                    'valign': 'top',
                    'align': 'center'
                })
                
                # Define cell format for text data - IMPROVED: ensure text_wrap is always True
                text_format = workbook.add_format({
                    'text_wrap': True,
                    'valign': 'top',
                    'align': 'left',
                    'border': 1
                })
                
                # Define cell format for numeric data
                number_format = workbook.add_format({
                    'valign': 'top',
                    'align': 'center',
                    'border': 1
                })
                
                # Define status format - IMPROVED: ensure text_wrap is always True and font size is appropriate
                status_format = workbook.add_format({
                    'valign': 'top',
                    'align': 'center',
                    'border': 1,
                    'text_wrap': True
                })

                # 8. Add document names as additional rows before headers
                # Make these cells span the entire width
                num_columns = len(df_excel.columns)
                worksheet.merge_range(0, 0, 0, num_columns-1, f'Document 1: {doc1_name}', doc_format)
                worksheet.merge_range(1, 0, 1, num_columns-1, f'Document 2: {doc2_name}', doc_format)
                
                # 9. Set column widths and apply formatting to header row
                for col_idx, column in enumerate(df_excel.columns):
                    # Set column width
                    if column in column_widths:
                        worksheet.set_column(col_idx, col_idx, column_widths[column])
                    else:
                        worksheet.set_column(col_idx, col_idx, 20)  # Default width
                    
                    # Apply header formatting
                    worksheet.write(2, col_idx, column, header_format)
                
                # IMPROVED: Better row height calculation based on actual content
                # 10. Format all data cells and set custom row heights
                for row_idx in range(len(df_excel)):
                    excel_row = row_idx + 3  # Adjust for header and document name rows
                    max_lines = 1  # Track max number of lines for row height calculation
                    
                    # PRE-ANALYZE ROW TO DETERMINE HEIGHT NEEDED
                    for col_idx, column in enumerate(df_excel.columns):
                        cell_value = df_excel.iloc[row_idx][column]
                        
                        # Convert any complex types to strings to prevent write errors
                        if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                            cell_value = str(cell_value)
                        
                        # Count approximate lines for row height calculation
                        if isinstance(cell_value, str):
                            # Get column width
                            col_width = column_widths.get(column, 20)
                            # Estimate characters per line based on column width
                            chars_per_line = col_width * 1.0  # IMPROVED: More conservative estimate
                            
                            # Count explicit newlines (add 1 because n newlines create n+1 lines)
                            explicit_newlines = cell_value.count('\n') + 1
                            
                            # Estimate wrapped lines (character count / chars per line)
                            # Ensure we don't divide by zero
                            if chars_per_line > 0:
                                wrapped_lines = max(1, len(cell_value) / chars_per_line)
                            else:
                                wrapped_lines = len(cell_value) / 20  # Fallback
                            
                            # Use the maximum of explicit newlines and wrapped lines
                            estimated_lines = max(explicit_newlines, wrapped_lines)
                            
                            # Update max_lines if this cell has more lines
                            max_lines = max(max_lines, estimated_lines)
                            
                            # IMPROVED: Add extra allowance for long text
                            if len(cell_value) > 500:  # For very long text
                                max_lines = max(max_lines * 1.2, max_lines + 2)
                    
                    # APPLY CELL FORMATTING AND WRITE DATA
                    for col_idx, column in enumerate(df_excel.columns):
                        cell_value = df_excel.iloc[row_idx][column]
                        
                        # Handle complex types
                        if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                            cell_value = str(cell_value)
                        
                        # Apply appropriate formatting based on column type
                        if pd.isna(cell_value):
                            # Handle NaN values
                            worksheet.write_blank(excel_row, col_idx, None, text_format)
                        # FIX: Check column name with case-insensitive comparison to handle both 'Score' and 'score'
                        elif column.lower() == 'score' and isinstance(cell_value, (int, float, str)):
                            # Try to convert to float first to handle string numbers
                            try:
                                num_value = float(cell_value)
                                worksheet.write_number(excel_row, col_idx, num_value, number_format)
                            except (ValueError, TypeError):
                                # If conversion fails, write as string
                                worksheet.write_string(excel_row, col_idx, str(cell_value), text_format)
                        elif isinstance(cell_value, (int, float)):
                            worksheet.write_number(excel_row, col_idx, float(cell_value), number_format)
                        elif column == 'Status':
                            # IMPROVED: Ensure status values are fully visible
                            worksheet.write_string(excel_row, col_idx, str(cell_value), status_format)
                        else:
                            worksheet.write_string(excel_row, col_idx, str(cell_value), text_format)
                    
                    # IMPROVED: Set row height calculation with better scaling factor and minimum height
                    # 18 points per line, minimum 30, maximum 600 (increased from 400)
                    row_height = min(max(30, max_lines * 18), 600)
                    
                    # IMPROVED: Add padding for rows with very long text to ensure visibility
                    if max_lines > 10:
                        row_height += 20  # Add extra padding for very tall rows
                    
                    worksheet.set_row(excel_row, row_height)
                
                # 11. Merge cells for consecutive identical 'Section Name' values
                if "Section Name" in df_excel.columns:
                    section_column_index = df_excel.columns.get_loc('Section Name')
                    
                    # Group by section name to identify rows to merge
                    current_row = 3  # Start after headers
                    current_section = None
                    merge_start = None
                    
                    for row_idx in range(len(df_excel)):
                        section_name = df_excel.iloc[row_idx]['Section Name']
                        
                        # Handle NaN values
                        if pd.isna(section_name):
                            section_name = ""
                        
                        # Convert to string if not already
                        if not isinstance(section_name, str):
                            section_name = str(section_name)
                        
                        if section_name != current_section:
                            # End previous merge if there was one
                            if current_section is not None and merge_start is not None and merge_start < current_row - 1:
                                worksheet.merge_range(
                                    merge_start, 
                                    section_column_index, 
                                    current_row - 1, 
                                    section_column_index, 
                                    current_section, 
                                    merge_format
                                )
                            elif current_section is not None:
                                # Single row section - no merge needed but still format it
                                worksheet.write(merge_start, section_column_index, current_section, merge_format)
                            
                            # Start new section
                            current_section = section_name
                            merge_start = current_row
                        
                        current_row += 1
                    
                    # Handle the last section
                    if current_section is not None and merge_start is not None and merge_start < current_row - 1:
                        worksheet.merge_range(
                            merge_start, 
                            section_column_index, 
                            current_row - 1, 
                            section_column_index, 
                            current_section, 
                            merge_format
                        )
                    elif current_section is not None:
                        # Single row section - no merge needed but still format it
                        worksheet.write(merge_start, section_column_index, current_section, merge_format)
                
                # Apply freeze panes to keep headers visible when scrolling
                worksheet.freeze_panes(3, 0)  # Freeze the first 3 rows (doc names + header)
                    
            # 12. Encode Excel file to base64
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

