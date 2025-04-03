import json
import numpy as np
import os
from openai import AzureOpenAI
import rapidfuzz
from rapidfuzz.distance import Levenshtein
from typing import List
import scipy.spatial
import fitz  # PyMuPDF
from PIL import Image
import base64
import random
import string
import math
from backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts

class TableExtract:
    def __init__(self,cfg):
        self.prompt = CompareDocPrompts()
        self.cfg = cfg
        self.platform_name:str  = str(self.cfg["PLATFORM"])
        self.api_base = str(self.cfg["GENERATOR"]["AZURE_ENDPOINT"])
        self.api_key =  str(self.cfg[self.platform_name]["AZURE_GENERATOR_KEY"])
        self.deployment_name = str(self.cfg["GENERATOR"]["AZURE_DEPLOYMENT"])
        self.api_version = str(self.cfg["GENERATOR"]["OPENAI_API_VERSION"])
    
    def inches_to_pixels(self,inches, dpi=96):
        """Convert inches to pixels using the given DPI (dots per inch)."""
        return int(inches * dpi)

    def extract_table_images(self,table_json_array, dpi=96, buffer=15):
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

    def extract_table_data(self,input_file, results_with_index=True):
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
        
        return table_data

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
       
        match_array_thresholded1, max_match_scores1 = self.get_best_match_levenshtein(table_text1, table_text2,threshold=0.2)
        # match_array_thresholded2, max_match_scores2 = get_best_match_cosine(embedding2, embedding1, threshold=0.5)        
        
        table_json_pairs = [
            (json_extracted_tables1_idx[idx1], json_extracted_tables2_idx[idx2])
            for idx1, idx2 in enumerate(match_array_thresholded1) if idx2 != -1
        ]
 
        return table_json_pairs, match_array_thresholded1


    def extract_table_content_difference_for_single_table(self,json_extracted_tables1, json_extracted_tables2):
        # Initialize the AzureOpenAI client
        client = AzureOpenAI(
            api_key=self.api_key,
            api_version=self.api_version,
            base_url=f"{self.api_base}/openai/deployments/{self.deployment_name}"
        )

        messages = [
            {"role": "system", "content": self.prompt.extract_table_content_difference_for_single_table_system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": self.prompt.extract_table_content_difference_for_single_table_user_prompt.format(
                            str(json_extracted_tables1), str(json_extracted_tables2)
                        )
                    },
                ],
            }
        ]

        # Make a chat completion request
        response = client.chat.completions.create(
            model=self.deployment_name,
            messages=messages,
            max_tokens=4096
        )

        # Get the assistant's reply
        assistant_reply = response.choices[0].message.content

        result = assistant_reply.strip().replace("json", "").strip()
        result = result.strip().replace("```", "")#.strip()

        response_json = json.loads(result)
        status = response_json.get("status", "Unknown")
        difference = response_json.get("differences", [])

        return status, difference
    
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
        pix = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2))  # 4x resolution
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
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


    # def extract_table_content_difference_for_all_tables(self,input_file1, input_file2, pdf_file1, pdf_file2):
        
    #     # Extract table data with and without indexes
    #     json_extracted_tables1_idx = self.extract_table_data(input_file1)
    #     json_extracted_tables2_idx = self.extract_table_data(input_file2)
        
    #     json_extracted_tables1 = self.extract_table_data(input_file1, results_with_index=False)
    #     json_extracted_tables2 = self.extract_table_data(input_file2, results_with_index=False)
        
    #     # Find matching table pairs
    #     table_json_pairs, match_array_thresholded1 = self.find_table_json_matching_pairs(
    #         json_extracted_tables1, json_extracted_tables2, 
    #         json_extracted_tables1_idx, json_extracted_tables2_idx
    #     )
        
    #     # Load JSON data
    #     with open(input_file1, "r") as file:
    #         data1 = json.load(file)
    #     with open(input_file2, "r") as file:
    #         data2 = json.load(file)
        
    #     table_data1 = data1.get("tables", [])
    #     table_data2 = data2.get("tables", [])
        
    #     # Extract table bounding boxes
    #     bounding_boxes1, page_num1 = self.extract_table_images(table_data1)
    #     bounding_boxes2, page_num2 = self.extract_table_images(table_data2)

    #     print(page_num1)
    #     print(page_num2)

    #     bounding_boxes1 = list(bounding_boxes1.values())
    #     bounding_boxes2 = list(bounding_boxes2.values())
    #     print(bounding_boxes1)
    #     print(bounding_boxes2)

    #     bbox_pairs = [
    #     (bounding_boxes1[idx1], bounding_boxes2[idx2])
    #     for idx1, idx2 in enumerate(match_array_thresholded1) if idx2 != -1
    #     ]

    #     print(bbox_pairs)

    #     page_pairs = [
    #     (page_num1[idx1], page_num2[idx2])
    #     for idx1, idx2 in enumerate(match_array_thresholded1) if idx2 != -1
    #     ]
    #     print("page_pairs")
    #     print(page_pairs)

    #     img_pairs = []
    #     for bbox, page in zip(bbox_pairs, page_pairs): 
    #         print(pdf_file1, page[0], bbox[0])
    #         table1_img = self.extract_bbox_from_pdf(pdf_file1, page[0], bbox[0])
    #         # table1_img.save("crop1.png")
    #         table2_img = self.extract_bbox_from_pdf(pdf_file2, page[1], bbox[1])
    #         # table2_img.save("crop2.png")
    #         img_pairs.append((table1_img, table2_img))

    #     TABLE_LEVEL_STATUS = []
    #     TABLE_LEVEL_DIFFERENCE = []
    #     FINAL_TABLE_COMPARE_ARRAY = []
        
    #     idx = 0
    #     for (table1, table2), img,bbox_pair,page_pair in zip(table_json_pairs, img_pairs,bbox_pairs,page_pairs):
    #         status, difference = self.extract_table_content_difference_for_single_table(table1, table2)
    #         TABLE_LEVEL_STATUS.append(status)
    #         TABLE_LEVEL_DIFFERENCE.append(difference)
    #         FINAL_TABLE_COMPARE_ARRAY.append((idx, img, status, difference,bbox_pair,page_pair))
    #         idx = idx + 1 

    #     print(FINAL_TABLE_COMPARE_ARRAY,flush=True)

    #     return FINAL_TABLE_COMPARE_ARRAY
    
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
            json_extracted_tables1_idx = self.extract_table_data(input_file1)
            json_extracted_tables2_idx = self.extract_table_data(input_file2)
            
            if not json_extracted_tables1_idx or not json_extracted_tables2_idx:
                print("Warning: No tables found in one or both documents", flush=True)
                if not json_extracted_tables2_idx:
                    print("DEBUG: Inside IF Statement with condition that Doc2 doesnt have any sought of table")
                    missing_bounding_boxes1, missing_page_list1 = self.extract_table_images(table_data1)
                    print("DEBUG: Bounding Box and Page List extracted",len(missing_bounding_boxes1)," ",len(missing_page_list1))
                    MISSING_FINAL_TABLE_COMPARE_ARRAY = []
                    print("DEBUG: Going inside for loop which is interating over the table_data of Doc1")
                    for i in range(len(table_data1)):
                        print("DEBUG: Inside For loop perfoming operations on Table: ",i+1)
                        missing_table1_img = self.extract_bbox_from_pdf(pdf_file1,missing_page_list1[i],missing_bounding_boxes1[f"table_{i+1}"])
                        print("DEBUG: Image of the particular Table Found")
                        MISSING_FINAL_TABLE_COMPARE_ARRAY.append((i,(missing_table1_img,missing_table1_img),"Missing","100",(missing_bounding_boxes1[f"table_{i+1}"],missing_bounding_boxes1[f"table_{i+1}"]),(missing_page_list1[i],1)))
                        print("DEBUG: Relevant Data appened to the Final Compare Array")
                    print("DEBUG: Len of the Final Compare Array:",len(MISSING_FINAL_TABLE_COMPARE_ARRAY))
                    print("DEBUG: Final Compare Array:",MISSING_FINAL_TABLE_COMPARE_ARRAY)
                    return MISSING_FINAL_TABLE_COMPARE_ARRAY
                else:
                    print("DEBUG: Inside IF Statement with condition that Doc1 doesnt have any sought of table")
                    new_bounding_boxes, new_page_list = self.extract_table_images(table_data2)
                    print("DEBUG: Bounding Box and Page List extracted",len(new_bounding_boxes)," ",len(new_page_list))
                    NEW_FINAL_TABLE_COMPARE_ARRAY = []
                    print("DEBUG: Going inside for loop which is interating over the table_data of Doc2")
                    for i in range(len(table_data2)):
                        print("DEBUG: Inside For loop perfoming operations on Table: ",i+1)
                        new_table_img = self.extract_bbox_from_pdf(pdf_file2,new_page_list[i],new_bounding_boxes[f"table_{i+1}"])
                        print("DEBUG: Image of the particular Table Found")
                        NEW_FINAL_TABLE_COMPARE_ARRAY.append((i,(new_table_img,new_table_img),"New","100",(new_bounding_boxes[f"table_{i+1}"],new_bounding_boxes[f"table_{i+1}"]),(1,new_page_list[i])))
                        print("DEBUG: Relavent Data appened to the Final Compare Array")
                    print("DEBUG: Len of the Final Compare Array:",len(NEW_FINAL_TABLE_COMPARE_ARRAY))
                    print("DEBUG: Final Compare Array:",NEW_FINAL_TABLE_COMPARE_ARRAY)
                    return NEW_FINAL_TABLE_COMPARE_ARRAY
            # if not json_extracted_tables1_idx or not json_extracted_tables2_idx:
            #     print("Warning: No tables found in one or both documents", flush=True)
            #     return []
            
            json_extracted_tables1 = self.extract_table_data(input_file1, results_with_index=False)
            json_extracted_tables2 = self.extract_table_data(input_file2, results_with_index=False)
            
            # Find matching table pairs
            table_json_pairs, match_array_thresholded1 = self.find_table_json_matching_pairs(
                json_extracted_tables1, json_extracted_tables2, 
                json_extracted_tables1_idx, json_extracted_tables2_idx
            )
            
            
            
            # if not table_data1 or not table_data2:
            #     print("Warning: No table data found in JSON", flush=True)
            #     return []
            
            # Extract table bounding boxes
            bounding_boxes1, page_list1 = self.extract_table_images(table_data1)
            bounding_boxes2, page_list2 = self.extract_table_images(table_data2)

            # Convert bounding_boxes dictionaries to lists while preserving order
            bounding_boxes1_list = []
            bounding_boxes2_list = []
            
            for i in range(len(table_data1)):
                table_id = f"table_{i+1}"
                if table_id in bounding_boxes1:
                    bounding_boxes1_list.append(bounding_boxes1[table_id])
                else:
                    print(f"Warning: {table_id} not found in bounding_boxes1", flush=True)
                    bounding_boxes1_list.append(None)  # Placeholder to maintain correct indices
            
            for i in range(len(table_data2)):
                table_id = f"table_{i+1}"
                if table_id in bounding_boxes2:
                    bounding_boxes2_list.append(bounding_boxes2[table_id])
                else:
                    print(f"Warning: {table_id} not found in bounding_boxes2", flush=True)
                    bounding_boxes2_list.append(None)  # Placeholder to maintain correct indices

            # Create pairs of bounding boxes based on matched tables
            bbox_pairs = []
            page_pairs = []
            valid_table_json_pairs = []
            
            for idx1, idx2 in enumerate(match_array_thresholded1):
                if idx2 == -1:
                    valid_table_json_pairs.append((json_extracted_tables1_idx[idx1],"Missing"))
                    # continue  # Skip unmatched tables
                    
                # Validate indices before proceeding
                if idx1 >= len(bounding_boxes1_list) or idx2 >= len(bounding_boxes2_list):
                    print(f"Warning: Index out of range: idx1={idx1}, idx2={idx2}, len(bbox1)={len(bounding_boxes1_list)}, len(bbox2)={len(bounding_boxes2_list)}", flush=True)
                    continue
                    
                # Skip if either bounding box is None
                if bounding_boxes1_list[idx1] is None or bounding_boxes2_list[idx2] is None:
                    print(f"Warning: Missing bounding box for table pair ({idx1}, {idx2})", flush=True)
                    continue
                    
                bbox_pairs.append((bounding_boxes1_list[idx1], bounding_boxes2_list[idx2]))
                
                # Handle page numbers safely
                page1 = 1  # Default to page 1
                page2 = 1  # Default to page 1
                
                # Try to get actual page numbers if available
                if idx1 < len(page_list1):
                    page1 = page_list1[idx1]
                elif page_list1:
                    page1 = page_list1[0]  # Use first page as fallback
                    
                if idx2 < len(page_list2):
                    page2 = page_list2[idx2]
                elif page_list2:
                    page2 = page_list2[0]  # Use first page as fallback
                    
                page_pairs.append((page1, page2))
                
                # Only add table pairs that have valid bounding boxes and pages
                if idx1 < len(json_extracted_tables1_idx) and idx2 < len(json_extracted_tables2_idx):
                    valid_table_json_pairs.append((json_extracted_tables1_idx[idx1], json_extracted_tables2_idx[idx2]))
                else:
                    print(f"Warning: Table indices out of range: idx1={idx1}, idx2={idx2}, tables1={len(json_extracted_tables1_idx)}, tables2={len(json_extracted_tables2_idx)}", flush=True)
                    continue
            if len(valid_table_json_pairs) < math.ceil((len(json_extracted_tables1) + len(json_extracted_tables2))/2):
                for table_pair in table_json_pairs:
                    print("DEBUG: Inside 1st For Loop")
                    for table_idx in json_extracted_tables2_idx:
                        print("DEBUG: Inside 2nd For Loop")
                        print("DEBUG: Both Index's:",table_pair[1]['tableIndex'],"  ",table_idx['tableIndex'])
                        if table_pair[1]['tableIndex'] == table_idx['tableIndex']:
                            continue            
                        valid_table_json_pairs.append(("New",json_extracted_tables2_idx[i]))
                        bbox_pairs.append((bounding_boxes1_list[-1],bounding_boxes2_list[int(table_idx['tableIndex'])]))
                        page1 = 1  # Default to page 1
                        page2 = 1  # Default to page 1
                        
                        # Try to get actual page numbers if available
                        if  table_pair[0]['tableIndex']< len(page_list1):
                            page1 = page_list1[table_pair[0]['tableIndex']]
                        elif page_list1:
                            page1 = page_list1[0]  # Use first page as fallback
                            
                        if table_idx['tableIndex'] < len(page_list2):
                            page2 = page_list2[table_idx['tableIndex']]
                        elif page_list2:
                            page2 = page_list2[0]  # Use first page as fallback
                            
                        page_pairs.append((page1, page2))
            if not bbox_pairs or not page_pairs or not valid_table_json_pairs:
                print("Warning: No valid table pairs found", flush=True)
                return []

            # Extract images for each valid pair
            img_pairs = []
            valid_indices = []
            valid_bbox_pairs = []
            valid_page_pairs = []
            final_table_json_pairs = []
            
            for i, ((bbox1, bbox2), (page1, page2)) in enumerate(zip(bbox_pairs, page_pairs)):
                try:
                    table1_img = self.extract_bbox_from_pdf(pdf_file1, page1, bbox1)
                    table2_img = self.extract_bbox_from_pdf(pdf_file2, page2, bbox2)
                    img_pairs.append((table1_img, table2_img))
                    valid_indices.append(i)
                    valid_bbox_pairs.append((bbox1, bbox2))
                    valid_page_pairs.append((page1, page2))
                    # final_table_json_pairs.append(table_pair)
                except Exception as e:
                    print(f"Error extracting images for pair {i}: {e}", flush=True)
            
            TABLE_LEVEL_STATUS = []
            TABLE_LEVEL_DIFFERENCE = []
            FINAL_TABLE_COMPARE_ARRAY = []
            
            # Process only valid pairs
            for idx, (table_pair, img, bbox_pair, page_pair) in enumerate(zip(
                    valid_table_json_pairs, img_pairs, valid_bbox_pairs, valid_page_pairs)):
                try:
                    if table_pair[1] == "Missing":
                        print("DEBUG: Missing")
                        status = "Missing"
                        difference = "100"
                        TABLE_LEVEL_STATUS.append(status)
                        TABLE_LEVEL_DIFFERENCE.append(difference)
                        FINAL_TABLE_COMPARE_ARRAY.append((idx, img, status, difference, bbox_pair, page_pair))
                    elif table_pair[0] == "New":
                        print("Status: New")
                        status = "New"
                        difference = "100"
                        TABLE_LEVEL_DIFFERENCE.append(difference)
                        FINAL_TABLE_COMPARE_ARRAY.append((idx, img, status, difference, bbox_pair, page_pair))
                    else:
                        status, difference = self.extract_table_content_difference_for_single_table(table_pair[0], table_pair[1])
                        TABLE_LEVEL_STATUS.append(status)
                        TABLE_LEVEL_DIFFERENCE.append(difference)
                        FINAL_TABLE_COMPARE_ARRAY.append((idx, img, status, difference, bbox_pair, page_pair))
                except Exception as e:
                    print(f"Error comparing tables {idx}: {e}", flush=True)
                    # Add a placeholder for failed comparisons
                    TABLE_LEVEL_STATUS.append("Error")
                    TABLE_LEVEL_DIFFERENCE.append([f"Error comparing tables: {str(e)}"])
                    FINAL_TABLE_COMPARE_ARRAY.append((idx, img, "Error", [f"Error comparing tables: {str(e)}"], bbox_pair, page_pair))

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