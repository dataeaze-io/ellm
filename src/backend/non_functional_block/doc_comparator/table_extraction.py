import json
import numpy as np
import os
import rapidfuzz
from rapidfuzz.distance import Levenshtein
from typing import List
import scipy.spatial
import fitz  # PyMuPDF
from PIL import Image
import base64
import random
import string
from src.backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
from src.backend.utils.tracer import trace
from src.backend.non_functional_block.doc_comparator.doc_comparison_schema import TableComparisonResponse

class TableExtract:
    def __init__(self,cfg,generator):
        self.prompt = CompareDocPrompts()
        self.cfg = cfg
        self.generator = generator

    def inches_to_pixels(self,inches, dpi=75):
        """Convert inches to pixels using the given DPI (dots per inch)."""
        return int(inches * dpi)

    def extract_table_images(self,table_json_array, dpi=75, buffer=15):
        """
        Extracts table bounding boxes using the table's boundingRegions and converts coordinates to pixels.

        Args:
            table_json_array (list): List of table objects containing bounding box information.
            dpi (int, optional): Dots per inch for conversion. Default is 96 DPI.
            buffer (int, optional): Extra pixels to add as buffer around the bounding box.

        Returns:
            dict: Dictionary containing table IDs as keys and their bounding boxes in pixels.
        """
        table_bounding_boxes = {}
        page_list = []

        for index, table in enumerate(table_json_array):
            table_id = f"table_{index+1}"

            # Ensure "boundingRegions" exist
            if "boundingRegions" not in table or not table["boundingRegions"]:
                print(f"Skipping {table_id}: No bounding region found.")
                continue

            # Extract bounding box from the table's bounding region
            polygons = [region["polygon"] for region in table["boundingRegions"]]
            # page_num = [page_list.append(region["pageNumber"]) for region in table["boundingRegions"]]
            for region in table["boundingRegions"]:
                page_list.append(region["pageNumber"])
            
            # Flatten polygon coordinates from all bounding regions
            x_coords = [coord for poly in polygons for coord in poly[0::2]]
            y_coords = [coord for poly in polygons for coord in poly[1::2]]

            # Determine bounding box
            left_x, right_x = min(x_coords), max(x_coords)
            top_y, bottom_y = min(y_coords), max(y_coords)

            # Convert to pixels and add buffer
            left_top = (
                self.inches_to_pixels(left_x, dpi) - buffer,
                self.inches_to_pixels(top_y, dpi) - buffer
            )
            right_bottom = (
                self.inches_to_pixels(right_x, dpi) + buffer,
                self.inches_to_pixels(bottom_y, dpi) + buffer
            )

            table_bounding_boxes[table_id] = [left_top, right_bottom]

        return table_bounding_boxes, page_list

    def extract_table_data(self,input_file, pdf_path=None, results_with_index=True):
        """
        Extracts table data from a JSON file and returns a structured list.
        
        Args:
            input_file (str): Path to the JSON file containing table data.
        
        Returns:
            list: A list of dictionaries, each representing a table with extracted cell data.
        """
        # Load the JSON file
        with open(input_file, "r") as f:
            json_data = json.load(f)

        # Extract tables from the JSON data
        # tables = json_data.get("analyzeResult", {}).get("tables", [])
        tables = json_data.get("tables", [])
        page_width = json_data['pages'][0]['width']
        # page_height = json_data['pages'][0]['height']

        print(f"Number of tables: {len(tables)}",flush=True)

        # Process each table and extract required fields
        table_data = []
        for table_index, table in enumerate(tables):
            extracted_data = {
                "tableIndex": table_index,
                "cells": []
            }
            cells = table.get("cells", [])

            if results_with_index :
                for cell in cells:
                    extracted_data["cells"].append({
                        "rowIndex": cell.get("rowIndex"),
                        "columnIndex": cell.get("columnIndex"),
                        "content": cell.get("content")
                    }
                    )
            else:
                for cell in cells:
                    extracted_data["cells"].append(
                        # "rowIndex": cell.get("rowIndex"),
                        # "columnIndex": cell.get("columnIndex"),
                        # "content":
                        cell.get("content")
                    )

            table_data.append(extracted_data)

        if pdf_path is not None :
            doc = fitz.open(pdf_path)
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(1, 1))  # 4x resolution
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            pix_w , pix_h = img.size

            dpi = pix_w/page_width
            # dpi = page_height/pix_h
        else :
            dpi = None
        
        return table_data, dpi

    def find_table_json_matching_pairs(self,table_data_list1, table_data_list2, json_extracted_tables1_idx, json_extracted_tables2_idx):
        """
        Computes the best cosine similarity matches between each element in table_data_list1 
        and every element in table_data_list2.
        
        Args:
            table_data_list1 (list): List of dictionaries containing table data for the first set of tables.
            table_data_list2 (list): List of dictionaries containing table data for the second set of tables.
        
        Returns:
            list: A list of tuples containing match_arr_thresholded, max_match_scores, and matching table pairs.
        """        
        table_json_pairs = []
        # print(table_data_list1[0]['cells'])
        table_text1 = [" ".join(table_data_list1[i]['cells']) for i in range(len(table_data_list1))]
        table_text2 = [" ".join(table_data_list2[i]['cells']) for i in range(len(table_data_list2))]
       
        match_array_thresholded1, max_match_scores1 = self.get_best_match_levenshtein(table_text1, table_text2,threshold=0.3)
        # match_array_thresholded2, max_match_scores2 = get_best_match_cosine(embedding2, embedding1, threshold=0.5)        
        
        table_json_pairs = [
            (json_extracted_tables1_idx[idx1], json_extracted_tables2_idx[idx2])
            for idx1, idx2 in enumerate(match_array_thresholded1) if idx2 != -1
        ]
 
        return table_json_pairs, match_array_thresholded1

    def extract_table_content_difference_for_single_table(self, json_extracted_tables1, json_extracted_tables2):
        """
        Extract table content differences using the generator instead of direct Azure OpenAI client.
        
        Args:
            json_extracted_tables1: First table data
            json_extracted_tables2: Second table data
            
        Returns:
            tuple: Status and differences
        """
        try:
            schema = json.dumps(TableComparisonResponse.model_json_schema(), indent=2)
            
            # Validate input data
            if not json_extracted_tables1 or not json_extracted_tables2:
                print("Warning: One or both tables are empty", flush=True)
                return "MISSING", ["Table structure completely different or missing"]
            
            # Create the messages for the API call using your existing prompt
            messages = [
                {
                    "role": "system", 
                    "content": self.prompt.extract_table_content_difference_for_single_table_system_prompt
                },
                {
                    "role": "user", 
                    "content": self.prompt.extract_table_content_difference_for_single_table_user_prompt.format(
                        schema=schema,
                        table1=str(json_extracted_tables1),
                        table2=str(json_extracted_tables2)
                    )
                }
            ]
            
            
            # Use the generator to get the response
            response_content = self.generator.generate_response(
                messages,
                feature="COMPARE_DOCUMENT"
            )
                        
            if not response_content or not response_content.strip():
                print("Error: Empty response from AI model", flush=True)
                return "Error", ["Empty response from AI model"]
            
            response_json = self.safe_parse_json(
            response_content, 
            retry_fn=self._retry_table_diff, 
            doc1=json_extracted_tables1, 
            doc2=json_extracted_tables2
            )

            if not response_json:
                # If still invalid after retry, treat as DIFFERENT with fallback
                return "DIFFERENT", {
                    "summary": ["Model failed to return valid JSON"],
                    "details": "Defaulted to DIFFERENT after retry.",
                    "highlighted": {}
                }

            status = response_json["status"]
            summary = response_json.get("summary", [])
            details = response_json.get("details", "")
            highlighted = response_json.get("highlighted", {})
   
            # Ensure summary is a list
            if not isinstance(summary, list):
                summary = [str(summary)] if summary else []
            
            # Post-processing: Handle SAME status with empty summary
            if status == "SAME" and (not summary or len(summary) == 0):
                summary = ["No differences between doc1 table and doc2 table."]
                print("Added default summary for SAME status", flush=True)
            
            # Create the structured response format
            structured_response = {
                "summary": summary,
                "details": details,
                "highlighted": highlighted
            }
            
            print(f"Successfully processed response: status={status}, summary={summary}", flush=True)
            return status, structured_response
            
        except Exception as e:
            print(f"Unexpected error in table comparison: {e}", flush=True)
            import traceback
            traceback.print_exc()
            return "Error", {"summary": [f"Comparison failed: {str(e)}"], "details": "An error occurred during table comparison.", "highlighted": {"content": ""}}

    def _clean_json_response(self, response_content):
        """Clean the response to extract valid JSON."""
        try:
            result = response_content.strip()
            
            # Remove common markdown patterns
            patterns_to_remove = [
                ("```json", "```"),
                ("```JSON", "```"),
                ("```", "```"),
                ("json", ""),
                ("JSON", "")
            ]
            
            for start, end in patterns_to_remove:
                if result.startswith(start) and result.endswith(end):
                    result = result[len(start):-len(end) if end else None].strip()
                    break
            
            # Find JSON object boundaries
            first_brace = result.find('{')
            last_brace = result.rfind('}')
            
            if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                result = result[first_brace:last_brace + 1]
            
            return result
        except Exception as e:
            print(f"Error cleaning JSON response: {e}", flush=True)
            return None
    
    def generate_random_string(self,length=6):
        # Create a pool of uppercase, lowercase letters and digits.
        characters = string.ascii_letters + string.digits
        # Randomly choose 'length' characters from the pool.
        return ''.join(random.choice(characters) for _ in range(length))
    
    def extract_bbox_from_pdf(self,pdf_path, page_number, bbox):
        """
        Extracts an image of the specified page from a PDF and crops it using the given bounding box.

        :param pdf_path: Path to the PDF file.
        :param page_number: The page number (1-based index) to extract.
        :param bbox: Tuple (x0, y0, x1, y1) representing the bounding box.
        :param output_path: Path to save the cropped image.
        :return: Cropped image.
        """
        # Open the PDF
        doc = fitz.open(pdf_path)
        
        # Ensure page number is valid
        if page_number < 1 or page_number > len(doc):
            raise ValueError(f"Page number {page_number} is out of range. PDF has {len(doc)} pages.")
        
        # Load the specified page (0-based index)
        page = doc[page_number - 1]
        
        # Convert the page to an image
        # pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # Increase resolution
        pix = page.get_pixmap(matrix=fitz.Matrix(1, 1))  # 4x resolution
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        # pix_w , pix_h = img.size
        # Crop the image using bbox
        bbox = tuple(sum(bbox, ()))

        cropped_img = img.crop(bbox)
        
        output_path = self.generate_random_string() + ".jpg"
        # Save the cropped image
        cropped_img.save(output_path)
        
        
        # Read the image and encode it in Base64
        with open(output_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode("utf-8")
        
        os.remove(output_path)    
        return base64_image


    
    @trace
    def extract_table_content_difference_for_all_tables(self, input_file1, input_file2, pdf_file1, pdf_file2):
        """
        Extracts and compares table content between two PDF documents.
        
        Args:
            input_file1 (str): Path to the first JSON file containing table data.
            input_file2 (str): Path to the second JSON file containing table data.
            pdf_file1 (str): Path to the first PDF file.
            pdf_file2 (str): Path to the second PDF file.
            
        Returns:
            list: A list of tuples containing table comparison results.
        """
        try:
            # Load JSON data
            with open(input_file1, "r") as file:
                data1 = json.load(file)
            with open(input_file2, "r") as file:
                data2 = json.load(file)
            
            table_data1 = data1.get("tables", [])
            table_data2 = data2.get("tables", [])
            # Extract table data with and without indexes
            json_extracted_tables1_idx, _ = self.extract_table_data(input_file1)
            json_extracted_tables2_idx, _ = self.extract_table_data(input_file2)

            json_extracted_tables1, dpi1 = self.extract_table_data(input_file1, pdf_path=pdf_file1,results_with_index=False)
            json_extracted_tables2, dpi2 = self.extract_table_data(input_file2, pdf_path=pdf_file2, results_with_index=False)
            
            if not json_extracted_tables1_idx or not json_extracted_tables2_idx:
                if not json_extracted_tables2_idx:
                    missing_bounding_boxes1, missing_page_list1 = self.extract_table_images(table_data1, dpi1)
                    MISSING_FINAL = []
                    for i in range(len(table_data1)):
                        missing_img = self.extract_bbox_from_pdf(pdf_file1, missing_page_list1[i],
                                                                missing_bounding_boxes1[f"table_{i+1}"])
                        MISSING_FINAL.append((i, (missing_img, missing_img), "MISSING", "100",
                                            (missing_bounding_boxes1[f"table_{i+1}"],
                                            missing_bounding_boxes1[f"table_{i+1}"]),
                                            (missing_page_list1[i], 1)))
                    return MISSING_FINAL
                else:
                    new_bounding_boxes2, new_page_list2 = self.extract_table_images(table_data2, dpi2)
                    NEW_FINAL = []
                    for i in range(len(table_data2)):
                        new_img = self.extract_bbox_from_pdf(pdf_file2, new_page_list2[i],
                                                            new_bounding_boxes2[f"table_{i+1}"])
                        NEW_FINAL.append((i, (new_img, new_img), "NEW", "100",
                                        (new_bounding_boxes2[f"table_{i+1}"],
                                        new_bounding_boxes2[f"table_{i+1}"]),
                                        (1, new_page_list2[i])))
                    return NEW_FINAL

            # Step 1: Find matching table pairs
            table_json_pairs, match_array_thresholded1 = self.find_table_json_matching_pairs(
                json_extracted_tables1, json_extracted_tables2,
                json_extracted_tables1_idx, json_extracted_tables2_idx
            )

            # Step 2: Extract bounding boxes + pages
            bounding_boxes1, page_list1 = self.extract_table_images(table_data1, dpi1)
            bounding_boxes2, page_list2 = self.extract_table_images(table_data2, dpi2)

            bounding_boxes1_list = [bounding_boxes1.get(f"table_{i+1}") for i in range(len(table_data1))]
            bounding_boxes2_list = [bounding_boxes2.get(f"table_{i+1}") for i in range(len(table_data2))]

            # Step 3: Build valid pairs from matches
            # Step 3: Build valid pairs from matches - FIXED VERSION
            valid_table_json_pairs = []
            bbox_pairs = []
            page_pairs = []

            # Track which doc2 indices have been matched
            matched_doc2_indices = set()
            
       
            # First pass: Add matched pairs and MISSING tables
            for idx1, idx2 in enumerate(match_array_thresholded1):
                if idx2 == -1:
                    # This doc1 table has no match - mark as MISSING
                    valid_table_json_pairs.append((json_extracted_tables1_idx[idx1], "MISSING"))
                    bbox_pairs.append((bounding_boxes1_list[idx1], None))
                    page1 = page_list1[idx1] if idx1 < len(page_list1) else 1
                    page_pairs.append((page1, 1))
                else:
                    # This is a valid match
                    matched_doc2_indices.add(idx2)
                    if idx1 < len(bounding_boxes1_list) and idx2 < len(bounding_boxes2_list):
                        valid_table_json_pairs.append((json_extracted_tables1_idx[idx1], json_extracted_tables2_idx[idx2]))
                        bbox_pairs.append((bounding_boxes1_list[idx1], bounding_boxes2_list[idx2]))
                        page1 = page_list1[idx1] if idx1 < len(page_list1) else 1
                        page2 = page_list2[idx2] if idx2 < len(page_list2) else 1
                        page_pairs.append((page1, page2))

            # Second pass: Add NEW tables (doc2 tables that weren't matched)
            for idx2 in range(len(json_extracted_tables2_idx)):
                if idx2 not in matched_doc2_indices:
                    t = json_extracted_tables2_idx[idx2]
                    valid_table_json_pairs.append(("NEW", t))
                    bbox_pairs.append((None, bounding_boxes2_list[t['tableIndex']]))
                    page1 = 1 if not page_list1 else page_list1[0]
                    page2 = page_list2[t['tableIndex']] if t['tableIndex'] < len(page_list2) else 1
                    page_pairs.append((page1, page2))
                    valid_table_json_pairs.append((json_extracted_tables1_idx[idx1], json_extracted_tables2_idx[idx2]))

            # Step 4: Add NEW tables (present only in doc2)
            matched_doc2_indices = {pair[1]['tableIndex'] for pair in table_json_pairs if isinstance(pair[1], dict)}
            unmatched_doc2 = [t for t in json_extracted_tables2_idx if t['tableIndex'] not in matched_doc2_indices]
            for t in unmatched_doc2:
                valid_table_json_pairs.append(("NEW", t))
                bbox_pairs.append((None, bounding_boxes2_list[t['tableIndex']]))
                page1 = 1 if not page_list1 else page_list1[0]
                page2 = page_list2[t['tableIndex']] if t['tableIndex'] < len(page_list2) else 1
                page_pairs.append((page1, page2))

            # Step 5: Add MISSING tables (present only in doc1)
            matched_doc1_indices = {pair[0]['tableIndex'] for pair in table_json_pairs if isinstance(pair[0], dict)}
            unmatched_doc1 = [t for t in json_extracted_tables1_idx if t['tableIndex'] not in matched_doc1_indices]
            for t in unmatched_doc1:
                valid_table_json_pairs.append((t, "MISSING"))
                bbox_pairs.append((bounding_boxes1_list[t['tableIndex']], None))
                page1 = page_list1[t['tableIndex']] if t['tableIndex'] < len(page_list1) else 1
                page2 = 1 if not page_list2 else page_list2[0]
                page_pairs.append((page1, page2))

            # Step 6: Extract images for valid pairs
            img_pairs, valid_bbox_pairs, valid_page_pairs = [], [], []
            for (bbox1, bbox2), (page1, page2) in zip(bbox_pairs, page_pairs):
                try:
                    img1 = self.extract_bbox_from_pdf(pdf_file1, page1, bbox1) if bbox1 else ""
                    img2 = self.extract_bbox_from_pdf(pdf_file2, page2, bbox2) if bbox2 else ""
                    img_pairs.append((img1, img2))
                    valid_bbox_pairs.append((bbox1, bbox2))
                    valid_page_pairs.append((page1, page2))
                except Exception as e:
                    print(f"Error extracting images: {e}", flush=True)

            # Step 7: Compare table content
            FINAL_TABLE_COMPARE_ARRAY = []
            for idx, (table_pair, img, bbox_pair, page_pair) in enumerate(zip(
                    valid_table_json_pairs, img_pairs, valid_bbox_pairs, valid_page_pairs)):

                if table_pair[1] == "MISSING":
                    status = "MISSING"
                    diff = {"summary": ["Table missing in document 2"],
                            "details": "Appears only in document 1.",
                            "highlighted": {"content": ""}}
                elif table_pair[0] == "NEW":
                    status = "NEW"
                    diff = {"summary": ["New table found in document 2"],
                            "details": "Appears only in document 2.",
                            "highlighted": {"content": ""}}
                elif not table_pair[0] or table_pair[0] == {}:
                    status = "NEW"
                    diff = {"summary": ["New table found in document 2"],
                            "details": "Appears only in document 2 (Doc1 had no table).",
                            "highlighted": {"content": ""}}

                elif not table_pair[1] or table_pair[1] == {}:
                    status = "MISSING"
                    diff = {"summary": ["Table missing in document 2"],
                            "details": "Appears only in document 1 (Doc2 had no table).",
                            "highlighted": {"content": ""}}
                else:
                    status, diff = self.extract_table_content_difference_for_single_table(table_pair[0], table_pair[1])

                FINAL_TABLE_COMPARE_ARRAY.append((idx, img, status, diff, bbox_pair, page_pair))

            return FINAL_TABLE_COMPARE_ARRAY
            
        except Exception as e:
            print(f"Error in table comparison: {str(e)}", flush=True)
            import traceback
            traceback.print_exc()
            return []

    def levenshtein_similarity_matrix(self,s1: List[str], s2: List[str]) -> np.array:
        return rapidfuzz.process.cdist(s1, s2,
                                    scorer=Levenshtein.normalized_similarity,
                                    workers=-1)
    
    def get_best_match_levenshtein(self, s1: List[str], s2: List[str], threshold: float = 0.8) -> List[str]:
        if not s1 or not s2:
            # Return an appropriate empty result or raise a custom exception
            return np.array([]), np.array([])
        
        arr: np.array = self.levenshtein_similarity_matrix(s1, s2)
        if arr.size == 0:
            return np.array([]), np.array([])
        
        arr[arr < threshold] = 0
        match_arr: np.array = arr.argmax(axis=1)
        max_match_scores: np.array = np.array([arr[i, match_arr[i]] for i in range(arr.shape[0])])
        match_arr_thresholded: np.array = np.where(max_match_scores == 0, -1, match_arr)
        return match_arr_thresholded, max_match_scores

    def cosine_similarity_matrix(self,s1: np.array, s2: np.array) -> np.array:
        return 1.0 - scipy.spatial.distance.cdist(s1, s2, 'cosine')

    def get_best_match_cosine(self,s1: np.array, s2: np.array, threshold: float = 0.8) -> List[str]:
        arr: np.array = self.cosine_similarity_matrix(s1, s2)
        arr[arr < threshold] = 0
        match_arr: np.array = arr.argmax(axis=1)
        max_match_scores: np.array = np.array([arr[i, match_arr[i]] for i in range(arr.shape[0])])
        match_arr_thresholded: np.array = np.where(max_match_scores == 0, -1, match_arr)
        return match_arr_thresholded, max_match_scores
    
    def safe_parse_json(self, response_content: str, retry_fn=None, doc1=None, doc2=None) -> dict:
        """
        Robust JSON extractor and normalizer for table comparison responses.
        If parsing fails, retries with stricter prompt instead of forcing DIFFERENT.
        """
        try:
            cleaned = self._clean_json_response(response_content)

            if not cleaned:
                if retry_fn and doc1 and doc2:
                    retry_response = retry_fn(doc1, doc2, strict=True)
                    return self.safe_parse_json(retry_response)  # retry once
                return None  # fail hard, caller decides

            try:
                data = json.loads(cleaned)
            except json.JSONDecodeError:
                import re
                match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
                if match:
                    data = json.loads(match.group(0))
                else:
                    if retry_fn and doc1 and doc2:
                        retry_response = retry_fn(doc1, doc2, strict=True)
                        return self.safe_parse_json(retry_response)
                    return None

            # Normalize keys
            normalized = {k.lower(): v for k, v in data.items()}

            # Status must be explicitly provided by model
            status = normalized.get("status") or normalized.get("similarity")
            if not status:
                return None  # force retry/failure

            status = str(status).upper().strip()
            if status not in ["SAME", "DIFFERENT", "MISSING"]:
                return None  # force retry/failure

            return {
                "status": status,
                "summary": normalized.get("summary", []),
                "details": normalized.get("details", ""),
                "highlighted": normalized.get("highlighted", {})
            }

        except Exception:
            return None


    def _retry_table_diff(self, table1, table2, strict=False):
        schema = json.dumps(TableComparisonResponse.model_json_schema(), indent=2)
        retry_prompt = self.prompt.extract_table_content_difference_for_single_table_user_prompt
        if strict:
            retry_prompt += "\n⚠️ IMPORTANT: Return valid JSON ONLY. Do not include text outside JSON."
        messages = [
            {"role": "system", "content": self.prompt.extract_table_content_difference_for_single_table_system_prompt},
            {"role": "user", "content": retry_prompt.format(schema=schema, table1=str(table1), table2=str(table2))}
        ]
        return self.generator.generate_response(messages, feature="COMPARE_DOCUMENT")
   
