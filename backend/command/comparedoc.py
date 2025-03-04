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
                        "document_id": [doc1_id, doc2_id],  # Include both document IDs as a list
                        "subject": f"{doc1_name}, {doc2_name}",  # Include both document names
                    },
                    use_function_name_as_class_name=False
                )
            
            handler1 = clause_extractor_handler(file1, self.generator, result_dir)
            RERA_list, RERA_headings, clause_id = handler1.extract_clauses()

            handler2 = clause_extractor_handler(file2, self.generator, result_dir)
            Agreement_list, Agreement_headings, _ = handler2.extract_clauses()
            print("RERA Agreement_list:",Agreement_list,flush=True)
    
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
        
        This version groups rows with the same section name—even if not consecutive in the original DataFrame—
        by reordering the DataFrame, and then merges consecutive rows in Excel so that the same section
        appears as one merged cell, while preserving the original clause order.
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

            # 5. Preserve original row order and normalize section names
            df_excel['_original_order'] = range(len(df_excel))
            # Fill NaN with empty string and strip whitespace for normalization
            df_excel['Section Name'] = df_excel['Section Name'].fillna("").astype(str).str.strip()

            # Determine first occurrence for each section (normalized)
            first_occurrence = df_excel.groupby('Section Name')['_original_order'].min().to_dict()

            # Sort by section first (using first occurrence) and then by original order
            df_excel = df_excel.sort_values(
                by=['Section Name', '_original_order'], 
                key=lambda col: col if col.name != 'Section Name' else col.map(first_occurrence)
            )
            # Alternatively, just sort by Section Name and _original_order:
            df_excel = df_excel.sort_values(by=['Section Name', '_original_order'])
            # Drop temporary column
            df_excel = df_excel.drop(columns=['_original_order'])

            print(f"Columns in df_excel after renaming and reordering: {df_excel.columns.tolist()}", flush=True)

            # 6. Additional sort by clause_id if present
            def parse_for_sort(col: pd.Series) -> pd.Series:
                if col.name == "Section Name":
                    def get_section_num(val):
                        if pd.isna(val) or val == "":
                            return 999999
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
                return col

            if "Section Name" in df_excel.columns and "clause_id" in df_excel.columns:
                df_excel = df_excel.sort_values(
                    by=["Section Name", "clause_id"],
                    key=parse_for_sort
                ).reset_index(drop=True)
            elif "Section Name" in df_excel.columns:
                df_excel.sort_values(by="Section Name", inplace=True)

            # Drop unnecessary columns
            columns_to_drop = ["clause_id", 'doc1_page', 'doc2_page']
            df_excel = df_excel.drop(columns=[col for col in columns_to_drop if col in df_excel.columns], errors='ignore')

            # 7. Convert complex data types (lists, dicts) to strings
            for column in df_excel.columns:
                df_excel[column] = df_excel[column].apply(
                    lambda x: str(x) if isinstance(x, (list, dict, tuple)) else x
                )

            # 8. Export DataFrame to Excel with merged cells and extra header rows
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='xlsxwriter', engine_kwargs={'options': {'strings_to_urls': False}}) as writer:
                # Write the DataFrame to Excel starting at row 2 (leaving space for document names)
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

                # 9. Add document names as additional rows before headers
                num_columns = len(df_excel.columns)
                worksheet.merge_range(0, 0, 0, num_columns - 1, f'Document 1: {doc1_name}', doc_format)
                worksheet.merge_range(1, 0, 1, num_columns - 1, f'Document 2: {doc2_name}', doc_format)

                # 10. Set column widths and apply header formatting
                for col_idx, column in enumerate(df_excel.columns):
                    # Set column width
                    if column in column_widths:
                        worksheet.set_column(col_idx, col_idx, column_widths[column])
                    else:
                        worksheet.set_column(col_idx, col_idx, 20)
                    worksheet.write(2, col_idx, column, header_format)

                # 11. Format data cells and set custom row heights
                for row_idx in range(len(df_excel)):
                    excel_row = row_idx + 3  # Data starts at row 3
                    max_lines = 1
                    # Pre-calculate row height
                    for col_idx, column in enumerate(df_excel.columns):
                        cell_value = df_excel.iloc[row_idx][column]
                        if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                            cell_value = str(cell_value)
                        
                        # Count approximate lines for row height calculation
                        if isinstance(cell_value, str):
                            col_width = column_widths.get(column, 20)
                            chars_per_line = col_width * 1.0
                            explicit_newlines = cell_value.count('\n') + 1
                            wrapped_lines = max(1, len(cell_value) / chars_per_line) if chars_per_line > 0 else len(cell_value) / 20
                            estimated_lines = max(explicit_newlines, wrapped_lines)
                            max_lines = max(max_lines, estimated_lines)
                            if len(cell_value) > 500:
                                max_lines = max(max_lines * 1.2, max_lines + 2)
                    # Write cells with proper formatting
                    for col_idx, column in enumerate(df_excel.columns):
                        cell_value = df_excel.iloc[row_idx][column]
                        if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                            cell_value = str(cell_value)
                        if pd.isna(cell_value):
                            worksheet.write_blank(excel_row, col_idx, None, text_format)
                        elif column.lower() == 'score' and isinstance(cell_value, (int, float, str)):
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

                # 12. Merge cells for consecutive rows with the same Section Name
                if "Section Name" in df_excel.columns:
                    section_col_idx = df_excel.columns.get_loc('Section Name')
                    # We will iterate row by row (Excel row numbers start at 3 for data)
                    start_merge = 3
                    current_section = None
                    for i in range(len(df_excel)):
                        excel_row = i + 3
                        # Normalize the section (strip extra spaces)
                        sec = str(df_excel.iloc[i]['Section Name']).strip()
                        if current_section is None:
                            current_section = sec
                            start_merge = excel_row
                        elif sec != current_section:
                            # Merge if more than one row in this group
                            if excel_row - 1 > start_merge:
                                worksheet.merge_range(start_merge, section_col_idx, excel_row - 1, section_col_idx, current_section, merge_format)
                            else:
                                worksheet.write(start_merge, section_col_idx, current_section, merge_format)
                            current_section = sec
                            start_merge = excel_row
                    # Merge the final group
                    if len(df_excel) + 3 - 1 > start_merge:
                        worksheet.merge_range(start_merge, section_col_idx, len(df_excel) + 3 - 1, section_col_idx, current_section, merge_format)
                    else:
                        worksheet.write(start_merge, section_col_idx, current_section, merge_format)

                # 13. Freeze panes so that the header rows remain visible
                worksheet.freeze_panes(3, 0)

            # 14. Encode Excel file to base64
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

