import os
import json
import base64
from backend.core.clause_extraction import ClauseExtractor
import re
from backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest,AnalyzeResult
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
        self.prompt = CompareDocPrompts()
    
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
        word_count_limit  = 7
        print("Word count limit",word_count_limit,flush=True)
        word_count = len(content.split())
        if role in ["pageheader", "pagefooter",'pagenumber'] or word_count < word_count_limit:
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

    def inches_to_pixels(self,inches, dpi=96):
        """Convert inches to pixels using the given DPI (dots per inch)."""
        return int(inches * dpi)

    def crop_and_save_image(self,img, bbox, output_path="cropped_image.png"):
        """
        Crops an image using the specified bounding box and saves it.
        
        :param img: The original image.
        :param bbox: Bounding box as (x0, y0, x1, y1).
        :param output_path: File path to save the cropped image.
        """
        cropped_img = img.crop(bbox)
        cropped_img.save(output_path)

    def get_bounding_box(self,polygon, page_img_w, page_img_h, page_width, page_height, buffer=15):
        """
        Converts polygon bounding coordinates to pixel values.
        
        :param polygon: List of coordinates defining the bounding box.
        :param page_img_w: Width of the page image in pixels.
        :param page_img_h: Height of the page image in pixels.
        :param page_width: Width of the page in inches.
        :param page_height: Height of the page in inches.
        :param buffer: Additional buffer around the bounding box.
        :return: Tuple representing the bounding box in pixels.
        """
        try:
            scale_factor_x = page_img_w / page_width
            scale_factor_y = page_img_h / page_height
            assert abs(scale_factor_x - scale_factor_y) < 0.01  # Ensure uniform scaling
            if abs(scale_factor_x - scale_factor_y) > 0.2:
                print("Warning: non-uniform scaling. PDF may be slightly off." , flush=True)
            dpi = scale_factor_x
            
            x_coords = [coord for i, coord in enumerate(polygon) if i % 2 == 0]
            y_coords = [coord for i, coord in enumerate(polygon) if i % 2 == 1]
            
            left_x, right_x = min(x_coords), max(x_coords)
            top_y, bottom_y = min(y_coords), max(y_coords)
            
            left_top = (
                self.inches_to_pixels(left_x, dpi) - buffer,
                self.inches_to_pixels(top_y, dpi) - buffer
            )
            right_bottom = (
                self.inches_to_pixels(right_x, dpi) + buffer,
                self.inches_to_pixels(bottom_y, dpi) + buffer
            )
        
            return (*left_top, *right_bottom), dpi
        except Exception as e:
            print(f"Error getting bounding box: {e}", flush=True)
            return None, None

    def get_clause_and_header(self,paragraphs,headings_list,ocr_result):
        """Assign clauses to headers using text styles."""
        try:
            header = ["NA"]
            clause_and_header = []
            gen = self.counter()
            for paragraph in paragraphs:
                content = paragraph["content"]
                page_num = paragraph["boundingRegions"][0]["pageNumber"]
                polygon = paragraph["boundingRegions"][0]["polygon"]
                page_width = ocr_result["pages"][page_num-1]["width"]
                page_height = ocr_result["pages"][page_num-1]["height"]
                page_img_w, page_img_h, img = self.get_pdf_page_dimensions(self.file_path, page_num)
                
                bounding_box, dpi  = self.get_bounding_box(polygon,page_img_w,page_img_h,page_width,page_height)
                # self.crop_and_save_image(img, bounding_box, output_path=f"page_{page_num}.png")
                if bounding_box is None or dpi is None:
                    bounding_box = (0, 0, 0, 0)  
                    dpi = 96  
                    print(f"Fallback bounding box used on page {page_num}", flush=True)
                    
                role = paragraph.get("role", " ")
                if role == "pageNumber":
                    continue
                matching_heading = self.check_content_in_header_list(content , headings_list)
                if matching_heading is not None:
                    header.append(matching_heading)
                    clause_and_header.append({"id": next(gen), "clause": content, "header": content,"page_num" : page_num, "bb_box":bounding_box,"type": paragraph["type"]})
                else:
                    clause_and_header.append({"id": next(gen), "clause": content, "header": header[-1],"page_num" : page_num, "bb_box":bounding_box, "type": paragraph["type"]})
            
            return clause_and_header
        except Exception as e:
            print(f"Error getting clauses and headers: {e}", flush=True)
    
    def extract_headings_from_image(self,image_path):
        """Extract headings using GPT-4o."""
        print("Extracting headings from image...",image_path, flush=True)
        input_text = self.prompt.extract_headings_from_image_prompt
        # input_text = (
        #     "Extract only the headers along with bullet points number if present from the text in this image. "
        #     "Do not extract subheadings."
        #     "Do NOT include explanations, descriptions, or any other text. "
        #     "Each header should be returned as plain text in a JSON array. "
        #     "If no headers are detected, return an empty array []."
        # )
        base64_image = self.encode_image(image_path)

        response = self.generator.generate_response(input_text=input_text, input_image_data=base64_image)
        if response is None:
            return []
        cleaned_response = response.strip().strip("```json").strip("```").strip()
    
        
        try:
            data = json.loads(cleaned_response)
            return [heading.strip() for heading in data if isinstance(data, list) and heading.strip()]
        except json.JSONDecodeError:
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
    
    def convert_pdf_to_images(self,pdf_path, output_folder="temp_images"):
        """Convert PDF pages to images using PyMuPDF (fitz)."""
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)

        doc = fitz.open(pdf_path)
        # doc = pymupdf.open(pdf_path)
        # images = pdf2image.convert_from_path(input_pdf_path, dpi=dpi,
        #                                  fmt=format,
        #                                  thread_count=4 * multiprocessing.cpu_count())
        image_paths = []
        for i in range(len(doc)):
            page = doc[i]
            pix = page.get_pixmap(matrix=fitz.Matrix(2,2))  # Scale 2x for better resolution
            image_path = os.path.join(output_folder, f"page_{i+1}.jpg")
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
            new_para_list = []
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
                        break
                
                # If we couldn't find a start index, skip this table
                if para_start_idx is None:
                    continue
                    
                # Find para_end_idx
                for i in range(cell_len-1, -1, -1):  # Changed range to include 0
                    if i >= len(table["cells"]) or "elements" not in table["cells"][i] or not table["cells"][i]["elements"]:
                        continue
                    else:
                        para_end_idx = int(self.extract_index(table["cells"][i]["elements"][0]))
                        break
                
                # If we couldn't find an end index, skip this table
                if para_end_idx is None:
                    continue
                    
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