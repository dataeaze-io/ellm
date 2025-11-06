import os
import re
import base64
import traceback
from pdf2image import convert_from_path
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_pymupdf4llm import PyMuPDF4LLMLoader
from langchain_community.docstore.document import Document
import requests
from typing import List, Dict, Any
import time
from io import BytesIO
import magic
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class PPStructV3ScannedDocumentTextExtractorRunpod:

    def __init__(self, config):
        self.config = config 
        self.base_url = config["PDF_PROCESSOR"]["BASE_URL"]
        self.api_key = config["PDF_PROCESSOR"]["API_KEY"]
 
    def extract_pages(self, pdf_path, poll_interval: int = 2) -> Dict[str, Any]:
        """
        Extract sections from documents.
        
        Args:
            file_paths: List of paths to PDF files
            poll_interval: Seconds to wait between polling for task status
            
        Returns:
            The extraction results
        """
        # Start extraction task
        try:
            file_id = os.path.splitext(os.path.basename(pdf_path))[0]
            with open(pdf_path, "rb") as f:
                file_binary = f.read()

            file_base64 = base64.b64encode(file_binary).decode('utf-8')
            files  = [{"file": (f"{file_id}.pdf", file_base64, "application/pdf")}]
            task_id = self._start_extraction_task(files)
            process_sections = self.config["PDF_PROCESSOR"]["PROCESS_SECTIONS"]
            process_bboxes = self.config["PDF_PROCESSOR"]["PROCESS_BBOX"]
            
            while True:
                status = self._check_task_status(task_id)
                if status.get("status") == "COMPLETED":
                    output = status.get('output', {})
                    page_list = self.get_pages(output)
                    page_docs = []
                    for ind, page in enumerate(page_list):
                        page_text = page.get("text", "").strip()
                        page_idx = page.get("idx", ind)
                        doc = Document(page_content=page_text, metadata={"page": page_idx})
                        page_docs.append(doc)
                    if process_sections:
                        if self.config["PDF_PROCESSOR"]["PAGES_AS_SECTIONS"]:
                            section_list = []
                            for ind, page in enumerate(page_list):
                                page_text = page.get("text", "").strip()
                                page_idx = page.get("idx", ind)
                                section_list.append({"chapter_name": f"Page {page_idx}", "text": page_text})
                        else:
                            section_list = self.get_section(output)
                    else:
                        section_list = None
                    if process_bboxes:
                        bboxes = self.get_bbox_text_mappings(output)
                    else:
                        bboxes = None 
                    
                    return dict(pages = page_docs, sections = section_list, bboxes = bboxes)
                    
                elif status.get("status") in ["IN_QUEUE", "IN_PROGRESS"]:
                    pass
                elif status.get("error") is not None:
                    raise Exception(f"Extraction failed: {status.get('message')}")
                time.sleep(poll_interval)
        except Exception as e:
            print("Error occurred inside scanned document extraction method:")
            print(f"Exception type: {type(e).__name__}")
            print(f"Exception message: {str(e)}")
            print("Full traceback:")
            print(traceback.format_exc())
    
    def _start_extraction_task(self, file_paths: List[str]) -> str:
        """Upload files and start extraction task."""
        try:
            data = { 'input': { "file_data":file_paths[0]['file'][1]} }
            headers = { 'Content-Type': 'application/json', 'Authorization': self.api_key }
            # response = requests.post('https://api.runpod.ai/v2/9qzw7fo36p7i1v/run', headers=headers, json=data)
            response = requests.post(self.base_url + '/run', headers=headers, json=data)
            response.raise_for_status()
            result = response.json()
            if "error" in result:
                raise Exception(result["error"])
            task_id = response.json().get("id")
            return task_id
        finally:
            pass

    def _check_task_status(self, task_id: str) -> Dict[str, Any]:
        """Check the status of an extraction task."""
        headers = { 'Content-Type': 'application/json', 'Authorization': self.api_key }
        response = requests.get(self.base_url + f"/status/{task_id}", headers = headers)
        # response = requests.get(f"{self.base_url}/tasks/{task_id}")
        response.raise_for_status()
        return response.json()

    def clean_unicode(self, text: str) -> str:
        """
        Cleans unwanted Unicode characters, LaTeX-style formatting, and encoding issues.
        """
        # Remove non-ASCII characters
        text = re.sub(r"[^\x00-\x7F]+", "", text)

        # Replace problematic LaTeX patterns
        text = re.sub(r"\$(\d+)\^\{\\mathrm\{(\w+)\}\}\$", r"\1\2", text)
        text = re.sub(r"\$(\d+)\^\{\\mathtt\{(\w+)\}\}\$", r"\1\2", text)
        text = re.sub(r"\\cdot", "·", text)
        text = re.sub(r"(\d+)\{\}(\d+)~\\mathsf\{pm\}", r"\1:\2 PM", text)

        # Replace common problematic escape sequences
        replacements = { r"\$\&\$": "&", r'\\"': '"', r"\\\)": ")", r"\\\(": "(", r"\\n": " ", r"\\t": " ", r"\\\\": "", r"\\": "", }
        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text)

        # Attempt to fix JSON-like structures
        text = re.sub(r"(\w+):", r'"\1":', text)  # Add quotes around keys
        text = re.sub(r",\s*}", "}", text)  # Remove trailing commas in objects
        text = re.sub(r",\s*]", "]", text)  # Remove trailing commas in arrays

        # Remove excess whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def clean_section_list(self, section_list: List[Dict[str, str]]):
        cleaned_section_list = []
        for section in section_list:
            text = section.get("text")
            chapter_name = section.get("chapter_name")
            if text == "" or chapter_name == "":
                pass
            else:
                text = text.strip()
                text = self.clean_unicode(text)
                cleaned_section_list.append({"chapter_name": chapter_name, "text": text})
        return cleaned_section_list
    
    def parse_merged_parsing_res(self, parsing_res_list: List[Dict[str, str]]):
        ignore_labels = ["table", "footnote", "seal", "formula", "algorithm"]
        title_labels = ["paragraph_title", "doc_title"]
        section_list = []
        chapter_name = ""
        text = ""
        for ind, block in enumerate(parsing_res_list):
            curr_label = block.get("block_label")
            curr_text = block.get("block_content")
            if curr_label in title_labels:
                section_list.append({"chapter_name": chapter_name, "text": text})
                chapter_name = curr_text
                text = ""
                continue
            if curr_label in ignore_labels:
                continue
            text += block.get("block_content")
            text += "\n"
        section_list.append({"chapter_name": chapter_name, "text": text})
        section_list = self.clean_section_list(section_list)
        return section_list 

    def get_section(self, output):
        merged_parsing_res_list = []
        output = sorted(output.items(), key = lambda x: int(x[0]))
        for page_num, page_data in output:
            layout_parsing_res = page_data.get("parsing_res_list")
            merged_parsing_res_list.extend(layout_parsing_res)
        section_list = self.parse_merged_parsing_res(merged_parsing_res_list)
        return section_list

    def get_pages(self, output):
        page_list = []
        for page_num, page_data in output.items():
            ocr_res = page_data.get("overall_ocr_res")
            rec_texts = ocr_res.get("rec_texts")
            text = "\n".join(rec_texts)
            page_list.append({"text": text, "idx" : int(page_num)})
        return sorted(page_list, key = lambda x: x.get("idx"))
    
    def get_bbox_text_mappings(self, out):
        mapping = {}
        for page_num, parsing_res in out.items():
            bbox_text_tups_list = []
            parsing_res_list = parsing_res["parsing_res_list"]
            for block in parsing_res_list:
                if block["block_label"] == "text":
                    bbox = block["block_bbox"]
                    content = block["block_content"]
                    bbox_text_tups_list.append((bbox, content))
            mapping[page_num] = bbox_text_tups_list
        return mapping


class PPStructV3ScannedDocumentTextExtractor:

    def __init__(self, config):
        self.config = config 
        self.base_url = config["PDF_PROCESSOR"]["BASE_URL"]  
        self.api_key = config["PDF_PROCESSOR"].get("API_KEY", None) 
 
    def extract_pages(self, pdf_path, poll_interval: int = 2) -> Dict[str, Any]:
        """
        Extract pages, sections, and bboxes from a PDF document.
        
        Args:
            pdf_path: Path to the PDF file
            poll_interval: Not used anymore (kept for backward compatibility)
            
        Returns:
            Dictionary containing pages, sections, and bboxes
        """
        try:
            file_id = os.path.splitext(os.path.basename(pdf_path))[0]
            
            with open(pdf_path, "rb") as f:
                file_binary = f.read()

            # Process document synchronously
            output = self._process_document_sync(file_id, file_binary)
            
            # Get configuration flags
            process_sections = self.config["PDF_PROCESSOR"]["PROCESS_SECTIONS"]
            process_bboxes = self.config["PDF_PROCESSOR"]["PROCESS_BBOX"]
            
            # Extract pages
            page_list = self.get_pages(output)
            page_docs = []
            for ind, page in enumerate(page_list):
                page_text = page.get("text", "").strip()
                page_idx = page.get("idx", ind)
                doc = Document(page_content=page_text, metadata={"page": page_idx})
                page_docs.append(doc)
            
            # Extract sections if needed
            section_list = None
            if process_sections:
                if self.config["PDF_PROCESSOR"]["PAGES_AS_SECTIONS"]:
                    section_list = []
                    for ind, page in enumerate(page_list):
                        page_text = page.get("text", "").strip()
                        page_idx = page.get("idx", ind)
                        section_list.append({"chapter_name": f"Page {page_idx}", "text": page_text})
                else:
                    section_list = self.get_section(output)
            
            # Extract bboxes if needed
            bboxes = None
            if process_bboxes:
                bboxes = self.get_bbox_text_mappings(output)
            
            return dict(pages=page_docs, sections=section_list, bboxes=bboxes)
            
        except Exception as e:
            print("Error occurred inside scanned document extraction method:")
            print(f"Exception type: {type(e).__name__}")
            print(f"Exception message: {str(e)}")
            print("Full traceback:")
            print(traceback.format_exc())
            raise e

    def _process_document_sync(self, file_id: str, file_binary: bytes) -> Dict[str, Any]:
        """Process document using FastAPI synchronous endpoint."""
        try:
            # Convert to base64 for the /process-base64 endpoint
            file_base64 = base64.b64encode(file_binary).decode('utf-8')
            
            data = {
                'file_data': file_base64,
                'filename': file_id
            }
            
            headers = {'Content-Type': 'application/json'}
            if self.api_key:
                headers['Authorization'] = f"Bearer {self.api_key}"
            
            # Make synchronous request to FastAPI
            response = requests.post(
                f"{self.base_url}/process-base64", 
                headers=headers, 
                json=data,
                timeout=300  # 5 minute timeout for processing
            )
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("status") != "success":
                raise Exception(f"Processing failed: {result}")
            
            return result.get("results", {})
            
        except requests.exceptions.Timeout:
            raise Exception("Request timeout - document processing took too long")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Request failed: {str(e)}")
        except Exception as e:
            raise Exception(f"Document processing failed: {str(e)}")

    def _process_document_with_file_upload(self, file_id: str, file_binary: bytes) -> Dict[str, Any]:
        """Alternative method using file upload endpoint."""
        try:
            # Determine file type
            mime_type = magic.from_buffer(file_binary, mime=True)
            if mime_type == "application/pdf":
                filename = f"{file_id}.pdf"
            else:
                raise Exception(f"Unsupported file type: {mime_type}")
            
            files = {'file': (filename, file_binary, mime_type)}
            headers = {}
            if self.api_key:
                headers['Authorization'] = f"Bearer {self.api_key}"
            
            response = requests.post(
                f"{self.base_url}/process-document",
                headers=headers,
                files=files,
                timeout=300
            )
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") != "success":
                raise Exception(f"Processing failed: {result}")
                
            return result.get("results", {})
            
        except Exception as e:
            raise Exception(f"File upload processing failed: {str(e)}")

    # Keep all your existing helper methods unchanged
    def clean_unicode(self, text: str) -> str:
        """
        Cleans unwanted Unicode characters, LaTeX-style formatting, and encoding issues.
        """
        # Remove non-ASCII characters
        text = re.sub(r"[^\x00-\x7F]+", "", text)

        # Replace problematic LaTeX patterns
        text = re.sub(r"\$(\d+)\^\{\\mathrm\{(\w+)\}\}\$", r"\1\2", text)
        text = re.sub(r"\$(\d+)\^\{\\mathtt\{(\w+)\}\}\$", r"\1\2", text)
        text = re.sub(r"\\cdot", "·", text)
        text = re.sub(r"(\d+)\{\}(\d+)~\\mathsf\{pm\}", r"\1:\2 PM", text)

        # Replace common problematic escape sequences
        replacements = { 
            r"\$\&\$": "&", r'\\"': '"', r"\\\)": ")", r"\\\(": "(", 
            r"\\n": " ", r"\\t": " ", r"\\\\": "", r"\\": "", 
        }
        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text)

        # Attempt to fix JSON-like structures
        text = re.sub(r"(\w+):", r'"\1":', text)  # Add quotes around keys
        text = re.sub(r",\s*}", "}", text)  # Remove trailing commas in objects
        text = re.sub(r",\s*]", "]", text)  # Remove trailing commas in arrays

        # Remove excess whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def clean_section_list(self, section_list: List[Dict[str, str]]):
        cleaned_section_list = []
        for section in section_list:
            text = section.get("text")
            chapter_name = section.get("chapter_name")
            if text == "" or chapter_name == "":
                pass
            else:
                text = text.strip()
                text = self.clean_unicode(text)
                cleaned_section_list.append({"chapter_name": chapter_name, "text": text})
        return cleaned_section_list
    
    def parse_merged_parsing_res(self, parsing_res_list: List[Dict[str, str]]):
        ignore_labels = ["table", "footnote", "seal", "formula", "algorithm"]
        title_labels = ["paragraph_title", "doc_title"]
        section_list = []
        chapter_name = ""
        text = ""
        for ind, block in enumerate(parsing_res_list):
            curr_label = block.get("block_label")
            curr_text = block.get("block_content")
            if curr_label in title_labels:
                section_list.append({"chapter_name": chapter_name, "text": text})
                chapter_name = curr_text
                text = ""
                continue
            if curr_label in ignore_labels:
                continue
            text += block.get("block_content")
            text += "\n"
        section_list.append({"chapter_name": chapter_name, "text": text})
        section_list = self.clean_section_list(section_list)
        return section_list 

    def get_section(self, output):
        merged_parsing_res_list = []
        output = sorted(output.items(), key = lambda x: int(x[0]))
        for page_num, page_data in output:
            layout_parsing_res = page_data.get("parsing_res_list")
            merged_parsing_res_list.extend(layout_parsing_res)
        section_list = self.parse_merged_parsing_res(merged_parsing_res_list)
        return section_list

    def get_pages(self, output):
        page_list = []
        for page_num, page_data in output.items():
            ocr_res = page_data.get("overall_ocr_res")
            rec_texts = ocr_res.get("rec_texts")
            text = "\n".join(rec_texts)
            page_list.append({"text": text, "idx" : int(page_num)})
        return sorted(page_list, key = lambda x: x.get("idx"))
    
    def get_bbox_text_mappings(self, output):
        mapping = {}
        for page_num, parsing_res in output.items():
            bbox_text_tups_list = []
            parsing_res_list = parsing_res["parsing_res_list"]
            for block in parsing_res_list:
                if block["block_label"] == "text":
                    bbox = block["block_bbox"]
                    content = block["block_content"]
                    bbox_text_tups_list.append((bbox, content))
            mapping[page_num] = bbox_text_tups_list
        return mapping

class DoclingScannedDocumentTextExtractor:
    """
    Class to extract text from scanned PDF documents using Azure OpenAI.
    """


    def __init__(self, config):
        self.base_url = config["PDF_PROCESSOR"]["BASE_URL"] 

    def extract_pages(self, pdf_path, poll_interval: int = 2) -> Dict[str, Any]:
        """
        Extract pages from PDF stored in DB.
        """
        
        #file_id = '1afce2c6'  # Or any test UUID present in DB
        #result = execute_query(f"select content from dodata where id='{file_id}';")
        #file_binary = result[0]['content']
        
        print("PDF path:", pdf_path, flush=True)

        file_id = os.path.splitext(os.path.basename(pdf_path))[0]
        #print("File ID:", file_id, flush=True)
        # Read the binary content of the file
        with open(pdf_path, "rb") as f:
            file_binary = f.read()


        files = [{"file": (f"{file_id}.pdf", BytesIO(file_binary), "application/pdf")}]

        #print("Files for extract_pages:", files, flush=True)
        task_id = self._start_extraction_task(files)
        print("Task ID:", task_id, flush=True)
        #while True:
        #    status = self._check_task_status(task_id)
        #    if status.get("status") == "completed":
        #        return status.get("result", {})
        #    elif status.get("status") == "error":
        #        raise Exception(f"Extraction failed: {status.get('message')}")
        #    time.sleep(poll_interval)
        
        while True:
            #print("Inside loop...", flush=True)
            status = self._check_task_status(task_id)
            #print("Status:", status, flush=True)
            if status.get("status") == "completed":
                result_pages = status.get("result", {}).get(f"{file_id}.pdf", [])

                extracted_docs = []
                for idx, page in enumerate(result_pages):
                    page_text = page.get("text", "").strip()
                    doc = Document(page_content=page_text, metadata={"page": idx})
                    extracted_docs.append(doc)
                    #print("doc: ", doc, flush=True)

                return extracted_docs

            elif status.get("status") == "error":
                raise Exception(f"Extraction failed: {status.get('message')}")
            time.sleep(poll_interval)

    def _start_extraction_task(self, file_paths: List[Dict[str, Any]]) -> str:
        """
        Upload files and start extraction task based on task_type.
        """
        files = []
        for path in file_paths:
            files.append(('files', path['file']))

        endpoint = "/extract-pages/" 
        print(f"Sending request to {self.base_url}{endpoint}", flush=True)

        try:
            response = requests.post(f"{self.base_url}{endpoint}", files=files)
            response.raise_for_status()
            result = response.json()
            print("Task started:", result, flush=True)
            if "error" in result:
                raise Exception(result["error"])
            return result["task_id"]
        finally:
            for file_tuple in files:
                if hasattr(file_tuple[1], 'close'):
                    file_tuple[1].close()

    def _check_task_status(self, task_id: str) -> Dict[str, Any]:
        """Poll the task status from the server."""
        response = requests.get(f"{self.base_url}/tasks/{task_id}")
        response.raise_for_status()
        return response.json()

class ScannedDocumentTextExtractor:
    def __init__(self, generator, pdf_path, temp_image_dir):
        """
        Initialize the ScannedDocumentTextExtractor with Generator and paths.
        
        :generator: Generator object to get responses from models.
        :param pdf_path: Path to the scanned PDF document.
        :param temp_image_dir: Directory to save temporary images.
        """
        self.generator = generator 
        self.pdf_path = pdf_path
        self.temp_image_dir = temp_image_dir
        os.makedirs(self.temp_image_dir, exist_ok=True)
        self.images = []
        self.base64_images = []

    @staticmethod
    def encode_image(image_path):
        """
        Encode an image file to a base64 string.

        :param image_path: Path to the image file.
        :return: Base64 encoded string of the image.
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def convert_pdf_to_images(self):
        """
        Convert each page of the PDF document into an image.
        """
        self.images = convert_from_path(self.pdf_path)

    def extract_text_from_images(self):
        """
        Extract text from each image using Azure OpenAI.

        :return: A list of tuples containing page numbers and extracted text.
        """
        logger.bind(phase="data_ingestion").info(f"Extracting text from images in {self.pdf_path}")
        extracted_texts = []
        for idx, page_image in enumerate(self.images):
            # Save the page image as a JPEG file
            image_filename = f"page_{idx + 1}.jpg"
            image_path = os.path.join(self.temp_image_dir, image_filename)
            page_image.save(image_path, "JPEG")

            # Encode the image to base64
            base64_image = self.encode_image(image_path)
            print("here--------------------------------------------")
            # Prepare the messages for the API call
            input_text = """You are an AI assistant for document analysis. Extract the text from the given image.
                             Extract and output only the text content visible in the image. 
                             Do not include any additional comments, explanations, or formatting in your response.
                            """

            print("Checkpoint 1", flush=True)
            response = self.generator.generate_response(input_text=input_text, input_image_data=base64_image, feature = "CHECKLIST_CREATION")
            print("Checkpoint 2", flush=True)

            # Extract the text from the response
            extracted_text = response 
            # extracted_texts.append((idx + 1, extracted_text))
            page = Document(page_content=extracted_text, metadata={'page':idx})
            extracted_texts.append(page)

        return extracted_texts

    def cleanup(self):
        """
        Remove the temporary images directory and its contents.
        """
        import shutil
        shutil.rmtree(self.temp_image_dir)

class PDFProcessor:
    def __init__(self, generator, temp_image_dir, config):
        """
        Initialize the PDFProcessor with paths and Generator.
        
        :generator: Generator object to get responses from models.
        :param pdf_path: Path to the PDF file.
        :param temp_image_dir: Directory to save temporary images.
        """
        self.generator = generator
        self.temp_image_dir = temp_image_dir
        self.config = config

    def is_scanned_pdf(self):
        """
        Determine if the PDF is a scanned document by attempting text extraction
        and checking text presence on the first 1-2 pages only.

        :return: True if scanned, False otherwise.
        """
        try:
            extractor_name = self.config.get('PDF_PROCESSOR', {}).get('TEXT_EXTRACTOR_NAME', 'PyMuPDF')

            if extractor_name == 'PyMuPDF4LLM':
                logger.bind(phase="data_ingestion").info("Using PyMuPDF4LLMLoader for digital PDF text extraction.")
                loader = PyMuPDF4LLMLoader(self.pdf_path)
            else:
                # Default to PyMuPDF
                logger.bind(phase="data_ingestion").info("Using PyMuPDFLoader for digital PDF text extraction.")
                loader = PyMuPDFLoader(self.pdf_path)
                
            pages = loader.lazy_load()  # Returns a generator
            
            # Convert first 1-2 pages from generator to list
            pages_to_check = []
            for i, page in enumerate(pages):
                if i >= 2:  # Stop after 2 pages
                    break
                pages_to_check.append(page)            
            if any(len(page.page_content.strip()) > 20 for page in pages_to_check):
                return False  # Found significant text content
            else:
                return True
        except Exception:
            pass

    def process_with_scanned_document_loader(self):
        """
        Process scanned PDFs using the ScannedDocumentTextExtractor class.

        :return: Extracted texts from the scanned PDF.
        """
        extractor = ScannedDocumentTextExtractor(
            self.generator,
            pdf_path=self.pdf_path,
            temp_image_dir=self.temp_image_dir
        )
        extractor.convert_pdf_to_images()
        extracted_texts = extractor.extract_text_from_images()
        extractor.cleanup()
        return extracted_texts

    def process_with_pipeline_scanned_document_loader(self):
        """
        Process scanned PDFs using the Docling API.

        :return: Extracted texts from the scanned PDF.
        """
        logger.bind(phase="data_ingestion").info("Processing scanned PDF.")
        if self.config['PDF_PROCESSOR']['TEXT_EXTRACTOR_NAME'] == "PPStruct":
            extractor = PPStructV3ScannedDocumentTextExtractor(config = self.config)
            extracted_texts = extractor.extract_pages(self.pdf_path)
        elif self.config['PDF_PROCESSOR']['TEXT_EXTRACTOR_NAME'] == "Docling":
            extractor = DoclingScannedDocumentTextExtractor(config = self.config)
            extracted_texts = extractor.extract_pages(self.pdf_path)
        else:
            extractor = ScannedDocumentTextExtractor(
                generator=self.generator,
                pdf_path=self.pdf_path,
                temp_image_dir=self.temp_image_dir
            )
            extractor.convert_pdf_to_images()
            extracted_texts = extractor.extract_text_from_images()
            extractor.cleanup()

        print(f"Text extracted from the PDF using {self.config['PDF_PROCESSOR']['TEXT_EXTRACTOR_NAME']} :", extracted_texts, flush=True)
        return extracted_texts
    
    def process_with_digital_pdf_loader(self):
        """
        Process digital PDFs using PyMuPDFLoader, PyMuPDF4LLMLoader, or DoclingLoader based on config.

        :return: Extracted texts from the digital PDF.
        """
        # Get TEXT_EXTRACTOR_NAME from config, default to PyMuPDF if not specified
        extractor_name = self.config.get('PDF_PROCESSOR', {}).get('TEXT_EXTRACTOR_NAME', 'PyMuPDF')

        if extractor_name == 'PyMuPDF4LLM':
            logger.bind(phase="data_ingestion").info("Using PyMuPDF4LLMLoader for digital PDF text extraction.")
            loader = PyMuPDF4LLMLoader(self.pdf_path)
        else:
            # Default to PyMuPDF
            logger.bind(phase="data_ingestion").info("Using PyMuPDFLoader for digital PDF text extraction.")
            loader = PyMuPDFLoader(self.pdf_path)

        pages = loader.lazy_load()  # Returns a generator
        
        # Convert generator to list if you need to return all pages
        pages_list = list(pages)
        return pages_list
    
    def process_pdf(self, pdf_path):
        """
        Main method to process the PDF based on its type.

        :return: Extracted texts from the PDF.
        """
        self.pdf_path = pdf_path

        # check if the text extractor name is PPStruct, if yes then always use the pipeline scanned document loader
        if self.config['PDF_PROCESSOR']['TEXT_EXTRACTOR_NAME'] == "PPStruct":
            return self.process_with_pipeline_scanned_document_loader()
        else:
            if self.is_scanned_pdf():
                logger.bind(phase="data_ingestion").info("Detected a scanned PDF. Using scanned document loader for text extraction.")
                print("Detected a scanned PDF. Using GPT-4 Vision for text extraction.")
                # return self.process_with_scanned_document_loader()
                return self.process_with_pipeline_scanned_document_loader() 
            else:
                logger.bind(phase="data_ingestion").info("Detected a digital PDF. Using PyPDFLoader for text extraction.")
                print("Detected a digital PDF. Using PyPDFLoader for text extraction.")
                return self.process_with_digital_pdf_loader()