import pandas as pd
import logging
import base64
import io 

class ExcelGeneration:
    def __init__(self):
        pass
    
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
        Also merges summary + details into a single Description column.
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
        # Build "Description" column
        def build_description(row):
            summary_text = ""
            summary_val = row.get("summary")

            if isinstance(summary_val, list):
                summary_text = "\n".join([f"- {str(s)}" for s in summary_val])
            elif isinstance(summary_val, str):
                summary_text = summary_val
            elif pd.notna(summary_val):
                summary_text = str(summary_val)

            details_text = row.get("details", "")
            desc = ""
            if summary_text:
                desc += "**Summary**\n" + summary_text + "\n\n"
            if details_text:
                desc += "**Details**\n" + str(details_text)
            return desc.strip()


        df_excel["Description"] = df_excel.apply(build_description, axis=1)

        # Drop unwanted columns
        columns_to_drop = [
            "Difference", "Bullets", "highlights", "Highlights",
            "summary", "details", "doc1_bb", "doc2_bb",
            "clause_id", "doc2_clause_type","highlighted_doc1", "highlighted_doc2"   # merged into Description
        ]
        df_excel = df_excel.drop(columns=[c for c in columns_to_drop if c in df_excel.columns], errors='ignore')

        # Keep ordering logic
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
    
    def _set_formats(self,workbook):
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
        return merge_format,doc_format,header_format,text_format,number_format,status_format

    def _write_data_cells(
        self, worksheet, export_df, row_idx, excel_row, column_widths,
        doc1_images, doc2_images, doc1_col_idx, doc2_col_idx,
        text_format, number_format, status_format, workbook
    ):
        """
        Write each cell with proper formatting and adjust row heights.
        """
        max_lines = 1  # track max lines in the row for height adjustment

        # Check if we need to insert images for this row
        has_doc1_img_data = doc1_col_idx is not None and row_idx < len(doc1_images) and not pd.isna(doc1_images.iloc[row_idx])
        has_doc2_img_data = doc2_col_idx is not None and row_idx < len(doc2_images) and not pd.isna(doc2_images.iloc[row_idx])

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
            max_lines = max(max_lines, 15)

        bold_format = workbook.add_format({'bold': True, 'valign': 'top', 'text_wrap': True})

        # Second pass: write each cell with proper formatting
        for col_idx, column in enumerate(export_df.columns):
            # Special handling for document columns that might need images
            if col_idx == doc1_col_idx and has_doc1_img_data:
                try:
                    img_data = doc1_images.iloc[row_idx]
                    if isinstance(img_data, str) and img_data.strip():
                        image_data = base64.b64decode(img_data)
                        image_buffer = io.BytesIO(image_data)
                        worksheet.insert_image(excel_row, col_idx, 'image.png',
                                               {'image_data': image_buffer, 'x_scale': 0.5, 'y_scale': 0.5})
                        continue  # Skip the standard cell writing

                except Exception as e:
                    logging.warning(f"Failed to insert doc1 image: {e}")

            elif col_idx == doc2_col_idx and has_doc2_img_data:
                try:
                    img_data = doc2_images.iloc[row_idx]
                    if isinstance(img_data, str) and img_data.strip():
                        image_data = base64.b64decode(img_data)
                        image_buffer = io.BytesIO(image_data)
                        worksheet.insert_image(excel_row, col_idx, 'image.png',
                                               {'image_data': image_buffer, 'x_scale': 0.5, 'y_scale': 0.5})
                        continue  # Skip the standard cell writing

                except Exception as e:
                    logging.warning(f"Failed to insert doc2 image: {e}")

            # Standard cell handling
            cell_value = export_df.iloc[row_idx][column]
            if not isinstance(cell_value, (str, int, float, bool)) and cell_value is not None:
                cell_value = str(cell_value)

            if pd.isna(cell_value):
                worksheet.write_blank(excel_row, col_idx, None, text_format)
            elif column in ['doc1_page_num', 'doc2_page_num']:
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
            elif isinstance(cell_value, str) and "**" in cell_value:
                parts = []
                tokens = cell_value.split("**")
                for i, token in enumerate(tokens):
                    if i % 2 == 1:  # inside ** **
                        parts.append(bold_format)
                        parts.append(token)
                    else:
                        if token:
                            parts.append(token)
                worksheet.write_rich_string(excel_row, col_idx, *parts, text_format)
            else:
                worksheet.write_string(excel_row, col_idx, str(cell_value), text_format)

        # Set row height based on content and images
        row_height = min(max(30, max_lines * 18), 600)
        if max_lines > 10:
            row_height += 20
        if has_doc1_img_data or has_doc2_img_data:
            row_height = max(row_height, 120)  # Minimum height for rows with images
        worksheet.set_row(excel_row, row_height)
    
    def _merge_doc1_page_num_cells(self, worksheet, export_df, merge_format):
        """
        Merge cells in the 'doc1_page_num' column for consecutive rows with the same value.
        """
        if "doc1_page_num" in export_df.columns:
            page_column_index = export_df.columns.get_loc('doc1_page_num')
            current_row = 3  # data rows start at row 3
            current_page = None
            merge_start = None

            for row_idx in range(len(export_df)):
                page_num = export_df.iloc[row_idx]['doc1_page_num']
                if pd.isna(page_num):
                    page_num = ""
                if not isinstance(page_num, str):
                    page_num = str(page_num)

                if page_num != current_page:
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
                'Description',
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
                'Description': 70,
                'String Matching Score(%)': 25,
                'doc2_page_num': 15
            }
            merge_format,doc_format,header_format,text_format,number_format,status_format = self._set_formats(workbook)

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
                excel_row = row_idx + 3
                self._write_data_cells(
                    worksheet, export_df, row_idx, excel_row, column_widths,
                    doc1_images, doc2_images, doc1_col_idx, doc2_col_idx,
                    text_format, number_format, status_format, workbook
                )

            self._merge_doc1_page_num_cells(worksheet, export_df, merge_format)

            # Freeze the top three rows (doc names and header)
            worksheet.freeze_panes(3, 0)

        # Return the Excel file as a base64-encoded string
        return base64.b64encode(excel_buffer.getvalue()).decode('utf-8')


    
    