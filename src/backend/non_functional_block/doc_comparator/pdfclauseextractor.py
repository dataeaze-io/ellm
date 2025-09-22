import os
import json
import base64
from src.backend.core.clause_extraction import ClauseExtractor
import re
from src.backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest
import fitz
import tempfile
import Levenshtein 
import pymupdf
from PIL import Image

class PDFClauseExtractor(ClauseExtractor):
    def __init__(self, generator, file_path, temp_image_dir,cfg):
        super().__init__(generator, file_path)
        self.temp_image_dir = temp_image_dir
        os.makedirs(self.temp_image_dir, exist_ok=True)
        self.images = []
        self.prompt = CompareDocPrompts()
        self.pdf_path = file_path
        self.cfg = cfg
        self.endpoint = self.cfg["OCR"]["DOCUMENT_INTELLIGENCE_ENDPOINT"]
        self.key = self.cfg["AZURE"]["DOCUMENT_INTELLIGENCE_KEY"]
        self.layout_model_name = self.cfg["OCR"]["LAYOUT_MODEL_NAME"]
        self.read_model_name = self.cfg["OCR"]["READ_MODEL_NAME"]
        self.file_path = file_path
        self.generator = generator 
        self.image_path = temp_image_dir
    
    @staticmethod
    def encode_image(image_path: str) -> str:
        """
        Encode an image file to a base64 string.
        
        :param image_path: Path to the image file.
        :return: Base64 encoded string of the image.
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def analyze_read(self, file_bytes: bytes):
        """
        Analyzes the given PDF bytes with Azure Document Intelligence Layout and Read models.
        Returns a dictionary that can be directly JSON-serialized.
        """
        print("Starting Azure Document Intelligence analysis...", flush=True)

        document_intelligence_client = DocumentIntelligenceClient(
            endpoint=self.endpoint,
            credential=AzureKeyCredential(self.key),
        )

        pdf_base64 = base64.b64encode(file_bytes).decode("utf-8")

        # 1) Use the Layout model
        layout_poller = document_intelligence_client.begin_analyze_document(
            self.layout_model_name,
           AnalyzeDocumentRequest(bytes_source=pdf_base64),
        )
        layout_result = layout_poller.result()      # <-- This is an AnalyzeResult object

        # 2) Use the Read model
        read_poller = document_intelligence_client.begin_analyze_document(
           self.read_model_name,
            AnalyzeDocumentRequest(bytes_source=pdf_base64),
        )
        read_result = read_poller.result()          # <-- Another AnalyzeResult object

        # 3) Convert both results to dictionaries
        layout_dict = layout_result.as_dict()       # Now a Python dict
        read_dict   = read_result.as_dict()         # Now a Python dict

        # 4) Merge paragraphs
        merged_paragraphs = self.merge_layout_and_read_paragraphs(
            layout_dict.get("paragraphs", []),
            read_dict.get("paragraphs", [])
        )

        # 5) Assign merged paragraphs and run the classification (e.g. “clause” vs “not a clause”)
        layout_dict["paragraphs"] = [self.process_paragraph(p) for p in merged_paragraphs]

        # layout_dict is now a normal Python dictionary without Azure SDK objects
        print("Completed analysis.")
        return layout_dict
    
    def get_page_number(self,paragraph: dict) -> int:
        """
        Safely extract the page number from either boundingRegions or bounding_regions.
        Returns None if not found.
        """
        # Check for 'boundingRegions' with 'pageNumber' (camelCase from newer Azure responses)
        if "boundingRegions" in paragraph and paragraph["boundingRegions"]:
            return paragraph["boundingRegions"][0].get("pageNumber")

        # Check for older naming 'bounding_regions' with 'page_number'
        if "bounding_regions" in paragraph and paragraph["bounding_regions"]:
            return paragraph["bounding_regions"][0].get("page_number")

        return None
    
    def merge_layout_and_read_paragraphs(self,layout_paragraphs, read_paragraphs):
        """
        Merges paragraphs from the read model into the layout model.
        When content and page number match:
        - Uses role from layout model if it's pageHeader, pageFooter, or pageNumber
        - Uses all other properties from read model
        """

        layout_mapping = {}
        special_roles = ['pageheader', 'pagefooter', 'pagenumber']

        print("DEBUG: ----- BUILDING LAYOUT MAPPING -----")
        for para in layout_paragraphs:
            # Print out roles for debugging
            role = para.get('role', '')
            print(f"  Layout paragraph role='{role}' content='{para.get('content', '')[:50]}...'")

        for para in layout_paragraphs:
            try:
                role = para.get('role', '')
                # We only map paragraphs that have a recognized role
                if role.lower() in special_roles:
                    page_num = self.get_page_number(para)
                    if page_num is None:
                        print("DEBUG: No bounding region or page number found for this layout paragraph; skipping.")
                        continue

                    content = para.get('content', '').strip()
                    # Build the exact key
                    key = f"{page_num}__{content}"
                    # Build the normalized key
                    normalized_content = re.sub(r'\s+', '', content).lower()
                    normalized_key = f"{page_num}__{normalized_content}"

                    layout_mapping[key] = role
                    layout_mapping[normalized_key] = role

            except Exception as e:
                print(f"DEBUG: Error mapping layout paragraph: {e}")
        print("\nDEBUG: ----- MERGING READ PARAGRAPHS -----")
        merged_paragraphs = []
        for read_para in read_paragraphs:
            merged_para = dict(read_para)  # start with read paragraph properties
            try:
                page_num = self.get_page_number(read_para)
                if page_num is None:
                    print("DEBUG: No bounding region or page number found for this read paragraph; skipping role match.")
                    merged_paragraphs.append(merged_para)
                    continue

                content = read_para.get('content', '').strip()
                key = f"{page_num}__{content}"
                normalized_content = re.sub(r'\s+', '', content).lower()
                normalized_key = f"{page_num}__{normalized_content}"

                if normalized_key in layout_mapping:
                    merged_para['role'] = layout_mapping[key]
                    print(f"DEBUG: Found exact key match => role='{layout_mapping[key]}'")
                # elif normalized_key in layout_mapping:
                #     merged_para['role'] = layout_mapping[normalized_key]
                #     print(f"DEBUG: Found normalized key match => role='{layout_mapping[normalized_key]}'")
                else:
                    print("DEBUG: No match found for this read paragraph in layout_mapping.")
            except Exception as e:
                print(f"DEBUG: Error processing read paragraph: {e}")

            merged_paragraphs.append(merged_para)

        print("DEBUG: ----- MERGE COMPLETE -----\n")
        return merged_paragraphs

    def process_paragraph(self,paragraph: dict) -> dict:
        """
        Adds a 'type' = 'clause' or 'not a clause' based on word count or role.
        """
        role = paragraph.get("role", "").lower()
        content = paragraph.get("content", "")
        word_count_limit = int(self.cfg["DOCCOMPARE"].get("WORD_COUNT_LIMIT", 7))
        apply_word_count_check = bool(self.cfg["DOCCOMPARE"].get("APPLY_WORD_COUNT_CHECK", True))
        word_count = len(content.split())
        if role in ["pageheader", "pagefooter",'pagenumber'] or (apply_word_count_check and word_count < word_count_limit):
            paragraph["type"] = "not a clause"
        else:
            paragraph["type"] = "clause"
        return paragraph

    def counter(self):
        num = 0
        while True:
            yield num
            num += 1
    
    def check_content_in_header_list(self, content, heading_list):
        try:
            for heading in heading_list:
                # Calculate the Levenshtein distance between the content and the current heading
                score = Levenshtein.distance(content, heading)
                    
                # If the score is less than 95, return True immediately
                if score < 5 and abs(len(content)-len(heading)) < 5 and len(content) > 2:
                    return heading
                if self.check_prefix(heading, content):
                    return heading
            # If none of the headings have a score below 95, return False
            return None
        except Exception as e:
            print(f"Error checking content in header list: {e}", flush=True)

    def check_prefix(self, heading, content):
        if content.startswith(heading) or re.sub(r'^[^A-Za-z]+', '', content).startswith(heading):
            print("Content starts with heading",heading,content,flush=True)
            return True
        return False

    def get_pdf_page_dimensions(self,pdf_path, page_number):
        """
        Retrieves the width and height of a specific page in a PDF.

        :param pdf_path: Path to the PDF file.
        :param page_number: The page number (1-based index) to extract dimensions for.
        :return: Tuple (width, height) of the page in points.
        """
        actual_pdf_path = self.cfg["DOCCOMPARE"]["UPLOAD_FOLDER"] + 'tmp.pdf'
        with open(actual_pdf_path, "wb") as f:
            f.write(pdf_path)

        doc = pymupdf.open(self.cfg["DOCCOMPARE"]["UPLOAD_FOLDER"]+'tmp.pdf')
        
        if page_number < 1 or page_number > len(doc):
            raise ValueError(f"Page number {page_number} is out of range. PDF has {len(doc)} pages.")
        
        page = doc[page_number - 1]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1, 1))
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        return page.rect.width, page.rect.height, img  # Width and height in points

    def crop_and_save_image(self,img, bbox, output_path="cropped_image.png"):
        """
        Crops an image using the specified bounding box and saves it.
        
        :param img: The original image.
        :param bbox: Bounding box as (x0, y0, x1, y1).
        :param output_path: File path to save the cropped image.
        """
        cropped_img = img.crop(bbox)
        cropped_img.save(output_path)
        
    def get_bounding_box(self, polygon, page_img_w, page_img_h, page_width, page_height, buffer=15):
        """
        Calculate bounding box from polygon coordinates with support for various resolutions.
        
        Args:
            polygon: List of coordinates [x1, y1, x2, y2, ...]
            page_img_w: Image width in pixels
            page_img_h: Image height in pixels
            page_width: PDF page width in PDF units
            page_height: PDF page height in PDF units
            buffer: Pixel buffer to add around the bounding box
            
        Returns:
            Tuple of (x1, y1, x2, y2) in pixels, and the effective DPI
        """
        try:
            # Thorough validation
            if not polygon or len(polygon) < 4:
                print(f"Invalid polygon: {polygon}", flush=True)
                return None, None
                
            if not all(isinstance(coord, (int, float)) for coord in polygon):
                print(f"Non-numeric coordinates in polygon: {polygon}", flush=True)
                return None, None
                
            if page_width <= 0 or page_height <= 0 or page_img_w <= 0 or page_img_h <= 0:
                print(f"Invalid dimensions: PDF={page_width}x{page_height}, Image={page_img_w}x{page_img_h}", flush=True)
                return None, None
            
            # Calculate scaling factors with sanity check
            scale_x = page_img_w / page_width
            scale_y = page_img_h / page_height
            
            # Check for extreme scaling factors that might indicate measurement unit issues
            if scale_x < 0.1 or scale_x > 1000 or scale_y < 0.1 or scale_y > 1000:
                print(f"Warning: Extreme scaling factors: X={scale_x}, Y={scale_y}", flush=True)
                # Try to detect and correct common unit mismatches
                if scale_x > 100 and scale_y > 100:
                    # PDF dimensions might be in points (1/72 inch) while polygon is in inches
                    scale_x /= 72
                    scale_y /= 72
                    print(f"Adjusted scaling factors: X={scale_x}, Y={scale_y}", flush=True)
            
            # Use consistent scaling - this handles differences in aspect ratio
            effective_dpi = (scale_x + scale_y) / 2
            
            # Extract x and y coordinates, handling different polygon formats
            x_coords = []
            y_coords = []
            
            # Try to detect polygon format (alternating x,y or pairs of points)
            if len(polygon) % 2 == 0:  # Likely alternating [x1,y1,x2,y2,...]
                x_coords = [polygon[i] for i in range(0, len(polygon), 2)]
                y_coords = [polygon[i] for i in range(1, len(polygon), 2)]
            else:
                # If format is unclear, try to infer it
                print(f"Warning: Polygon has odd number of elements: {polygon}", flush=True)
                # Default to alternating format for the valid portion
                x_coords = [polygon[i] for i in range(0, len(polygon) - 1, 2)]
                y_coords = [polygon[i] for i in range(1, len(polygon), 2)]
            
            # Ensure we have coordinates
            if not x_coords or not y_coords:
                print(f"Failed to extract coordinates from polygon: {polygon}", flush=True)
                return None, None
            
            # Find min/max coordinates
            min_x, max_x = min(x_coords), max(x_coords)
            min_y, max_y = min(y_coords), max(y_coords)
            
            # Validate coordinate ranges
            if max_x - min_x < 0.001 or max_y - min_y < 0.001:
                print(f"Warning: Very small or zero coordinate range: X={min_x}-{max_x}, Y={min_y}-{max_y}", flush=True)
                # Expand tiny boxes slightly to ensure visibility
                if max_x - min_x < 0.001:
                    max_x = min_x + 0.1
                if max_y - min_y < 0.001:
                    max_y = min_y + 0.1
            
            # Convert to pixel coordinates with appropriate scaling
            x1 = max(0, int(min_x * scale_x - buffer))
            y1 = max(0, int(min_y * scale_y - buffer))
            x2 = min(page_img_w, int(max_x * scale_x + buffer))
            y2 = min(page_img_h, int(max_y * scale_y + buffer))
            
            # Ensure box has reasonable dimensions
            if x2 - x1 < 5 or y2 - y1 < 5:
                print(f"Warning: Very small bounding box: {x1},{y1},{x2},{y2}", flush=True)
                # Expand tiny boxes
                if x2 - x1 < 5:
                    x2 = min(page_img_w, x1 + 5)
                if y2 - y1 < 5:
                    y2 = min(page_img_h, y1 + 5)
            
            # Debug info
            print(f"Coordinate ranges - X: {min_x}-{max_x}, Y: {min_y}-{max_y}", flush=True)
            print(f"Final box (px): ({x1}, {y1}), ({x2}, {y2})", flush=True)
            
            return (x1, y1, x2, y2), effective_dpi
            
        except Exception as e:
            print(f"Error in get_bounding_box: {e}", flush=True)
            import traceback
            print(traceback.format_exc(), flush=True)
            return None, None

    def get_clause_and_header(self, paragraphs, headings_list, ocr_result):
        """
        Assign clauses to headers and calculate bounding boxes.
        Works with various image resolutions and content types.
        
        Args:
            paragraphs: List of paragraph objects
            headings_list: List of headings
            ocr_result: OCR results containing page information
            
        Returns:
            List of clause and header information
        """
        try:
            header = ["NA"]
            clause_and_header = []
            gen = self.counter()
            
            # Process all paragraphs
            for paragraph in paragraphs:
                try:
                    # Skip if no bounding regions
                    if "boundingRegions" not in paragraph or not paragraph["boundingRegions"]:
                        continue
                    
                    # Get basic paragraph info
                    content = paragraph.get("content", "")
                    
                    # Skip empty content
                    if not content.strip():
                        continue
                    
                    # Skip page numbers
                    role = paragraph.get("role", "")
                    if role == "pageNumber":
                        continue
                    
                    # Process each bounding region
                    for region in paragraph["boundingRegions"]:
                        page_num = region.get("pageNumber", 0)
                        
                        # Skip invalid pages
                        if page_num < 1 or page_num > len(ocr_result["pages"]):
                            continue
                        
                        # Skip regions without polygon
                        if "polygon" not in region:
                            continue
                            
                        polygon = region["polygon"]
                        
                        # Get page dimensions
                        page = ocr_result["pages"][page_num-1]
                        page_width = page.get("width", 0)
                        page_height = page.get("height", 0)
                        
                        try:
                            # Get image dimensions
                            page_img_w, page_img_h, img = self.get_pdf_page_dimensions(self.file_path, page_num)
                        except Exception as e:
                            print(f"Error getting page dimensions for page {page_num}: {e}", flush=True)
                            continue
                        
                        # Use standard buffer size for all paragraphs
                        buffer = 15
                        
                        # Calculate bounding box
                        bounding_box, dpi = self.get_bounding_box(
                            polygon, page_img_w, page_img_h, page_width, page_height, buffer=buffer
                        )
                        
                        # Use fallback if needed
                        if bounding_box is None:
                            # Default to full page with margins
                            bounding_box = (
                                int(page_img_w * 0.05),
                                int(page_img_h * 0.05),
                                int(page_img_w * 0.95),
                                int(page_img_h * 0.95)
                            )                            
                        # Check if content is a heading
                        matching_heading = self.check_content_in_header_list(content, headings_list)
                        
                        # Create record
                        item = {
                            "id": next(gen),
                            "clause": content,
                            "page_num": page_num,
                            "bb_box": bounding_box,
                            "type": paragraph.get("type", "unknown")
                        }
                        
                        # Set header information
                        if matching_heading:
                            header.append(matching_heading)
                            item["header"] = matching_heading
                        else:
                            item["header"] = header[-1]
                        
                        clause_and_header.append(item)
                        
                except Exception as e:
                    print(f"Error processing paragraph: {e}", flush=True)
                    continue
            
            return clause_and_header
            
        except Exception as e:
            print(f"Error in get_clause_and_header: {e}", flush=True)
            import traceback
            print(traceback.format_exc(), flush=True)
            return []

    def inches_to_pixels(self, inches, dpi=72):
        """
        Convert inches to pixels using DPI.
        Handles various input types safely.
        """
        try:
            # Convert to float if possible
            if isinstance(inches, str):
                try:
                    inches = float(inches)
                except ValueError:
                    print(f"Warning: Cannot convert '{inches}' to number, using 0", flush=True)
                    return 0
                    
            if not isinstance(inches, (int, float)):
                print(f"Warning: Non-numeric inch value: {inches} ({type(inches)}), using 0", flush=True)
                return 0
                
            if inches < 0:
                print(f"Warning: Negative inch value: {inches}, using absolute value", flush=True)
                inches = abs(inches)
                
            # Ensure dpi is reasonable
            if dpi <= 0:
                print(f"Warning: Invalid DPI: {dpi}, using 72", flush=True)
                dpi = 72
                
            return int(round(inches * dpi))
            
        except Exception as e:
            print(f"Error in inches_to_pixels: {e}", flush=True)
            return 0
    
    def _clean_and_validate_json_response(self, response):
        """Clean and validate JSON response from GPT-4o."""
        if not response:
            print("Warning: Empty response from model")
            return []


        # Clean response: remove code fences if present
        cleaned_response = response.strip()
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.strip("`")
            cleaned_response = cleaned_response.replace("json", "", 1).strip()

        try:
            data = json.loads(cleaned_response)
            
            # Validate that we got a list
            if not isinstance(data, list):
                print(f"Warning: Expected list but got {type(data).__name__}")
                return []

            headings = []
            for item in data:
                if isinstance(item, str) and item.strip():
                    headings.append(item.strip())
                elif isinstance(item, dict) and 'heading' in item:
                    heading = item['heading']
                    if isinstance(heading, str) and heading.strip():
                        headings.append(heading.strip())
            
            return headings
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}\nCleaned response was: {repr(cleaned_response)}")
            return []
        except Exception as e:
            print(f"Unexpected error processing JSON response: {e}")
            return []


    def extract_headings_from_image(self, image_path):
        """Extract headings using GPT-4o.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            list: List of extracted headings
        """
        try:
            input_text = self.prompt.extract_headings_from_image_prompt
            base64_image = self.encode_image(image_path)

            response = self.generator.generate_response(
                input_text=input_text, 
                input_image_data=base64_image,
                feature="COMPARE_DOCUMENT",
            )
            
            return self._clean_and_validate_json_response(response)
        except Exception as e:
            print(f"Error extracting headings from image: {e}", flush=True)
            return []

    def download_file(self,url):
        # Parse the URL to extract the file extension
        # parsed_url = urlparse(url)
        # path = parsed_url.path  # e.g., /doc-comparison/fa26906946e14444.pdf
        # file_name = os.path.basename(path)  # e.g., fa26906946e14444.pdf
        # file_ext = os.path.splitext(file_name)[1]  # e.g., .pdf        
        # # Download the file
        # response = requests.get(url)
        # response.raise_for_status()  # Raise an error for bad responses
        
        # Create a temporary file with the extracted suffix
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        with open(temp_file.name, 'wb') as f:
            # f.write(response.content)
            f.write(url)
            
        print(f"Downloaded file to: {temp_file.name}", flush=True)
        return temp_file.name
    
    def convert_pdf_to_images(self,pdf_path, output_folder=None):
        """Convert PDF pages to images using PyMuPDF (fitz)."""
        if output_folder is None:
            output_folder = self.temp_image_dir
            
        os.makedirs(output_folder, exist_ok=True)

        doc = fitz.open(pdf_path)
        # doc = pymupdf.open(pdf_path)
        # images = pdf2image.convert_from_path(input_pdf_path, dpi=dpi,
        #                                  fmt=format,
        #                                  thread_count=4 * multiprocessing.cpu_count())
        image_paths = []
        for i in range(len(doc)):
            page = doc[i]
            pix = page.get_pixmap(matrix=fitz.Matrix(2,2))  # Scale 2x for better resolution
            doc_unique_name = pdf_path.split("/")[-1].split(".")[0]
            image_path = os.path.join(output_folder, f"{doc_unique_name}_page_{i+1}.jpg")
            pix.save(image_path)
            image_paths.append(image_path)
        return image_paths
    
    def extract_index(self,string_idx):
        try:
            numbers = re.findall(r'\d+', string_idx)  # Find all numbers in the string
            return numbers[-1] if numbers else None 
        except Exception as e:
            print(f"Error extracting index: {e}", flush=True)
    def delete_para_content(self,para_to_skip,result):
        try:
            para_list = result["paragraphs"]
            new_para_list = []
            idx = 0
            for para in para_list:
                skip = False
                for para_skip_range in para_to_skip:
                    if idx>=para_skip_range["start_idx"] and idx<=para_skip_range["end_idx"]:
                        skip = True
                        break
                if not skip:
                    new_para_list.append(para)
                idx=idx+1
            return new_para_list
        except Exception as e:          
            print(f"Error deleting paragraphs: {e}", flush=True)
    
    # def skip_tables_from_paragraphs(self,result):
    #     try:
    #         gen = self.counter()
    #         paragraphs_dict = result["paragraphs"]
    #         new_para_list = []
    #         tables_dict = result["tables"]
    #         para_to_skip = []
    #         table_placeholder_in_para_list = []
    #         print("Tables dict",tables_dict,len(tables_dict),flush=True)
    #         for table in tables_dict:
    #             cell_len = len(table["cells"])
    #             print("Cell len",cell_len,flush=True)
    #             for cell in table["cells"]:
    #                 if "elements" not in cell:
    #                     continue
    #                 else:
    #                     para_start_idx = int(self.extract_index(cell["elements"][0]))
    #                     break
    #             for i in range(cell_len-1,0,-1):
    #                 if "elements" not in table["cells"][i]:
    #                     continue
    #                 else:
    #                     para_end_idx = int(self.extract_index(table["cells"][i]["elements"][0]))
    #                     break
    #             para_to_skip.append({"start_idx":para_start_idx,"end_idx":para_end_idx})
    #             table_placeholder_in_para_list.append({"table_idx":next(gen),"para_before_table":paragraphs_dict[para_start_idx-1]})
    #         return table_placeholder_in_para_list,para_to_skip
    #     except Exception as e:
    #         print(f"Error skipping tables from paragraphs: {e}", flush=True)

    def skip_tables_from_paragraphs(self, result):
        try:
            gen = self.counter()
            paragraphs_dict = result["paragraphs"]  # This is actually a list, not a dict
            tables_dict = result["tables"]
            para_to_skip = []
            table_placeholder_in_para_list = []
            
            for table in tables_dict:
                cell_len = len(table["cells"])
                print("Cell len", cell_len, flush=True)
                
                # Initialize with default values
                para_start_idx = None
                para_end_idx = None
                
                # Find para_start_idx
                for cell in table["cells"]:
                    if "elements" not in cell or not cell["elements"]:
                        continue
                    else:
                        para_start_idx = int(self.extract_index(cell["elements"][0]))
                        start_content = cell["content"]
                        print("DEBUG: Start Index and its content:",str(para_start_idx)+" "+start_content)
                        break
                
                # If we couldn't find a start index, skip this table
                if para_start_idx is None:
                    continue

                if not paragraphs_dict[para_start_idx]["content"].startswith(start_content):
                    print("DEBUG: Start Content",start_content+" "+str(para_start_idx))
                    para_start_idx = self.__find__correct__index(para_start_idx,paragraphs_dict,start_content,cell_len+20,start = True)
                    print("DEBUG: Start Content after finding start index:",start_content+" "+str(para_start_idx))
                else:
                    print("DEBUG: Else End Content",start_content)
                    
                # Find para_end_idx
                for i in range(cell_len-1, -1, -1):  # Changed range to include 0
                    if i >= len(table["cells"]) or "elements" not in table["cells"][i] or not table["cells"][i]["elements"]:
                        continue
                    else:
                        # para_end_idx = int(self.extract_index(table["cells"][i]["elements"][0]))
                        end_content = table["cells"][i]["content"]
                        print("DEBUG: Para end index and its content:",str(para_end_idx) +" "+end_content)
                        break
                
                # If we couldn't find an end index, skip this table
                # if para_end_idx is None:
                #     continue
                
                para_end_idx = para_start_idx + cell_len - 1
                if not paragraphs_dict[para_end_idx]["content"].startswith(end_content):
                    print("DEBUG: End Content",end_content+" "+str(para_end_idx))
                    para_end_idx = self.__find__correct__index(para_end_idx,paragraphs_dict,end_content,cell_len+20)
                    print("DEBUG: End Content after finding end index:",end_content+" "+str(para_end_idx))
                else:
                    print("DEBUG: Else End Content",end_content)
                    
                para_to_skip.append({"start_idx": para_start_idx, "end_idx": para_end_idx})
                
                # Check if para_start_idx-1 is valid before accessing paragraphs_dict
                para_before_table = paragraphs_dict[para_start_idx-1] if para_start_idx > 0 and para_start_idx-1 < len(paragraphs_dict) else {}
                
                table_placeholder_in_para_list.append({
                    "table_idx": next(gen),
                    "para_before_table": para_before_table
                })
                
            return table_placeholder_in_para_list, para_to_skip
            
        except Exception as e:
            print(f"Error skipping tables from paragraphs: {e}", flush=True)
            return [], []  # Return empty lists on error to avoid further issues
        
        
    def get_page_dimensions(self, result):
        try:
            pages = result["pages"]
            page_dimensions = {}
            for page in pages:
                page_num = page["pageNumber"]
                width = page["width"]
                height = page["height"]
                page_dimensions[page_num] = {"width": width, "height": height}
            return page_dimensions
        except Exception as e:
            print(f"Error getting page dimensions: {e}", flush=True)

    def __find__correct__index(self,index,paragraphs_dict,current_content,cell_len,start = False):
        if not start:
            tolerance = 1
            while(tolerance<=cell_len):
                temp_para_idx = index - tolerance
                if temp_para_idx < 0 :
                    break
                if paragraphs_dict[temp_para_idx]["content"].endswith(current_content):
                    return(temp_para_idx)
                else:
                    tolerance = tolerance + 1
            tolerance = 1
            while(tolerance<=cell_len):
                temp_para_idx = index + tolerance
                if temp_para_idx >= len(paragraphs_dict):
                    break
                else:
                    if paragraphs_dict[temp_para_idx]["content"].endswith(current_content):
                        return(temp_para_idx)
                    else:
                        tolerance = tolerance + 1
        else:
            tolerance = 1
            while(tolerance<=cell_len):
                temp_para_idx = index - tolerance
                if temp_para_idx < 0 :
                    break
                if paragraphs_dict[temp_para_idx]["content"].startswith(current_content):
                    print("DEBUG: Temp Index",temp_para_idx)
                    return(temp_para_idx)
                tolerance = tolerance + 1
            tolerance = 1
            while(tolerance<=cell_len):
                temp_para_idx = index + tolerance
                if temp_para_idx >= len(paragraphs_dict):
                    break
                else:
                    if paragraphs_dict[temp_para_idx]["content"].startswith(current_content):
                        return(temp_para_idx)
                    tolerance = tolerance + 1
        return(index)
    
    def process_pdf(self, pdf_path, extracted_result):
        """Process PDF by extracting headings and mapping clauses to them."""
        try:
            local_pdf_path = self.download_file(pdf_path)
            image_paths = self.convert_pdf_to_images(local_pdf_path)
            
            # Aggregate headings from all pages
            all_headings = []
            for image_path in image_paths:
                headings = self.extract_headings_from_image(image_path)
                print("Extracted headings from image:", headings, flush=True)
                all_headings.extend(headings)
            
            print("after for loop", flush=True)
            
            # Remove duplicates and any empty strings
            unique_headings = list({heading.strip() for heading in all_headings if heading.strip()})
            print("Unique headings:", flush=True)
            
            # Find paragraph which are part of table
            table_placeholder_in_para_list, para_to_skip = self.skip_tables_from_paragraphs(extracted_result)
            print("Table placeholder in para list", flush=True)
            
            # Deleteing Paragraphs which are part of table
            paragraph_without_table = self.delete_para_content(para_to_skip,extracted_result)
            print("Paragraph without table", flush=True)
            # Map clauses to the aggregated headings only once
            clauses_and_headers = self.get_clause_and_header(paragraph_without_table, unique_headings,extracted_result)
            print("Clauses and headers", flush=True)
            # Get page dimensions
            page_dimensions = self.get_page_dimensions(extracted_result)
            print("Page dimensions", flush=True)
            # self.cleanup_images(image_paths)
            return clauses_and_headers,local_pdf_path,table_placeholder_in_para_list,image_paths, page_dimensions
        except Exception as e:
            print(f"Error processing PDF: {e}", flush=True)
            return [], pdf_path, [], [], {}

    def cleanup_images(self,image_paths):
        """Remove temporary image files."""
        try:
            for image_path in image_paths:
                try:
                    os.remove(image_path)
                except Exception:
                    pass
        except Exception as e:        
            print(f"Error cleaning up images: {e}", flush=True)
    
    def extract_clauses(self:"PDFClauseExtractor") -> list:
        """
        Process a PDF using the scanned document loader for clause extraction.

        :param pdf_path: Path to the PDF file.
        :return: A list containing the Clause_Text strings from each page.
        """
        print("Processing PDF with OCR",flush=True)        
        analyze_read_result = self.analyze_read(self.file_path)
        process_pdf_final_output,local_pdf_path, table_placeholder_in_para_list,image_paths, page_dimensions = self.process_pdf(self.file_path, analyze_read_result)
        result = json.dumps(process_pdf_final_output, indent=2)
        return result,local_pdf_path,table_placeholder_in_para_list,analyze_read_result,image_paths, page_dimensions