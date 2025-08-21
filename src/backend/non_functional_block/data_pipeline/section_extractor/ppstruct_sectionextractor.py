import base64 
from typing import List, Dict
import re
import requests
import time
import traceback
from typing import Any
from tqdm import tqdm
from src.backend.non_functional_block.data_pipeline.core.abstrct_sectionextractor import AbstractSectionextractor
import magic

class PpstructSectionextractorRunpod(AbstractSectionextractor):
    """Client for the document section extraction API."""
    
    def __init__(self, config, **kwargs):
        self.config = config

        # Validate required keys in kwargs
        required_kwargs = ['connector', 'text_db']
        missing_kwargs = [key for key in required_kwargs if key not in kwargs]
        if missing_kwargs:
            raise ValueError(f"Missing required kwargs: {', '.join(missing_kwargs)}")

        self.connector = kwargs['connector']
        self.text_db = kwargs['text_db']

        # Validate config keys
        try:
            section_config = config["SECTION_EXTRACTOR"]
            self.base_url = section_config["BASE_URL"]
            self.api_key = section_config["API_KEY"]
        except KeyError as e:
            raise KeyError(f"Missing key in config['SECTION_EXTRACTOR']: {e}")
        
    def extract_section(self, metadata, file_text=None, poll_interval: int = 2, content = None) -> Dict[str, Any]:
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
            file_id =metadata['id']
            print(f"Extracting sections for file {file_id}", flush=True)
            if not content:
                result=self.text_db.execute_query(f"select content from docdata where id='{file_id}';")
                file_binary = result[0]['content']
            else:
                file_binary = content
            file_base64 = base64.b64encode(file_binary).decode('utf-8')
            files  = [{"file": (f"{file_id}.pdf", file_base64, "application/pdf")}]
            task_id = self._start_extraction_task(files)
            
            while True:
                status = self._check_task_status(task_id)
                if status.get("status") == "COMPLETED":
                    output = status.get('output', {})
                    if self.config["SECTION_EXTRACTOR"]["PAGES_AS_SECTIONS"]:
                        section_list = []
                        page_list = self.get_pages(output)
                        for ind, page in enumerate(page_list):
                            page_text = page.get("text", "").strip()
                            page_idx = page.get("idx", ind)
                            section_list.append({"chapter_name": f"Page {page_idx}", "text": page_text})
                    else:
                        section_list = self.get_section(output)
                    return {file_id : section_list}
                elif status.get("status") in ["IN_QUEUE", "IN_PROGRESS"]:
                    pass
                elif status.get("error") is not None:
                    raise Exception(f"Extraction failed: {status.get('message')}")
                time.sleep(poll_interval)
        except Exception as e:
            print("Error occurred inside extract_section method:")
            print(f"Exception type: {type(e).__name__}")
            print(f"Exception message: {str(e)}")
            print("Full traceback:")
            print(traceback.format_exc())
    
    def _start_extraction_task(self, file_paths: List[str]) -> str:
        """Upload files and start extraction task."""
        try:
            data = { 'input': { "file_data":file_paths[0]['file'][1]} }
            headers = { 'Content-Type': 'application/json', 'Authorization': self.api_key }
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

    def process_long_pdf_in_chunks(self, doc_id, chunk_size=12, remainder_threshold=5):
        all_texts = []
        page_count_query_template = "select count(*) as count from docmeta where id like '{doc_id}%' and meta->>'doc_type'='page';"
        page_count_query = page_count_query_template.format(doc_id=doc_id)
        total_pages = self.text_db.execute_query(page_count_query)
        total_pages = int(total_pages[0]['count'])
        print(f"Total pages: {total_pages}")
        if total_pages <= chunk_size + remainder_threshold:
            # Process all pages at once if the total pages are within the threshold
            doc_text_template = "select text from doctext where id ='{doc_id}';"
            doc_text_query = doc_text_template.format(doc_id=doc_id)
            all_text = self.text_db.execute_query(doc_text_query)
            all_text = all_text[0]['text']
            all_texts.append(all_text)
            print("Checkpoint : Processed all pages at once")
        else:
            # Process the PDF in chunks
            for start_page in range(0, total_pages, chunk_size):
                end_page = min(start_page + chunk_size, total_pages)
                # Check if the remainder is within the threshold
                if start_page + chunk_size >= total_pages - remainder_threshold:
                    end_page = total_pages  # Include all remaining pages in the last chunk

                chunk_text = ''
                print(f"Processing pages {start_page + 1} to {end_page}")
                
                for page_num in tqdm(range(start_page, end_page)):
                    page_text_query_template = "select text from doctext where id ='{doc_id}-{page_num}';"
                    page_text_query = page_text_query_template.format(doc_id=doc_id, page_num=page_num)
                    text = self.text_db.execute_query(page_text_query)
                    text = text[0]['text']
                    chunk_text += text
                all_texts.append(chunk_text)
                
                if end_page == total_pages:
                    break
            
        return all_texts

class PpstructSectionextractor(AbstractSectionextractor):
    """Client for the FastAPI-based document section extraction service."""
    
    def __init__(self, config, **kwargs):
        self.config = config

        # Validate required keys in kwargs
        required_kwargs = ['connector', 'text_db']
        missing_kwargs = [key for key in required_kwargs if key not in kwargs]
        if missing_kwargs:
            raise ValueError(f"Missing required kwargs: {', '.join(missing_kwargs)}")

        self.connector = kwargs['connector']
        self.text_db = kwargs['text_db']

        # Validate config keys
        try:
            section_config = config["SECTION_EXTRACTOR"]
            self.base_url = section_config["BASE_URL"]
            self.api_key = section_config.get("API_KEY", None)
        except KeyError as e:
            raise KeyError(f"Missing key in config['SECTION_EXTRACTOR']: {e}")
        
    def extract_section(self, metadata, file_text=None, poll_interval: int = 2, content = None) -> Dict[str, Any]:
        """
        Extract sections from documents using FastAPI endpoint.
        
        Args:
            metadata: Document metadata containing file ID
            file_text: Not used in this implementation
            poll_interval: Not needed for synchronous FastAPI calls
            content: Binary content of the file
            
        Returns:
            The extraction results
        """
        try:
            file_id = metadata['id']
            print(f"Extracting sections for file {file_id}", flush=True)
            
            if not content:
                result = self.text_db.execute_query(f"select content from docdata where id='{file_id}';")
                file_binary = result[0]['content']
            else:
                file_binary = content
            
            # Process the document (now synchronously)
            output = self._process_document_sync(file_id, file_binary)
            
            if self.config["SECTION_EXTRACTOR"]["PAGES_AS_SECTIONS"]:
                section_list = []
                page_list = self.get_pages(output)
                for ind, page in enumerate(page_list):
                    page_text = page.get("text", "").strip()
                    page_idx = page.get("idx", ind)
                    section_list.append({"chapter_name": f"Page {page_idx}", "text": page_text})
            else:
                section_list = self.get_section(output)
            
            return {file_id: section_list}
            
        except Exception as e:
            print("Error occurred inside extract_section method:")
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
            # Determine file extension based on content
            mime_type = magic.from_buffer(file_binary, mime=True)
            if mime_type == "application/pdf":
                filename = f"{file_id}.pdf"
            elif mime_type == "image/jpeg":
                filename = f"{file_id}.jpg"
            elif mime_type == "image/png":
                filename = f"{file_id}.png"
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

    
    def _start_extraction_task(self, file_paths: List[str]) -> str:
        """Upload files and start extraction task."""
        try:
            data = { 'input': { "file_data":file_paths[0]['file'][1]} }
            headers = { 'Content-Type': 'application/json', 'Authorization': self.api_key }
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

    def process_long_pdf_in_chunks(self, doc_id, chunk_size=12, remainder_threshold=5):
        all_texts = []
        page_count_query_template = "select count(*) as count from docmeta where id like '{doc_id}%' and meta->>'doc_type'='page';"
        page_count_query = page_count_query_template.format(doc_id=doc_id)
        total_pages = self.text_db.execute_query(page_count_query)
        total_pages = int(total_pages[0]['count'])
        print(f"Total pages: {total_pages}")
        if total_pages <= chunk_size + remainder_threshold:
            # Process all pages at once if the total pages are within the threshold
            doc_text_template = "select text from doctext where id ='{doc_id}';"
            doc_text_query = doc_text_template.format(doc_id=doc_id)
            all_text = self.text_db.execute_query(doc_text_query)
            all_text = all_text[0]['text']
            all_texts.append(all_text)
            print("Checkpoint : Processed all pages at once")
        else:
            # Process the PDF in chunks
            for start_page in range(0, total_pages, chunk_size):
                end_page = min(start_page + chunk_size, total_pages)
                # Check if the remainder is within the threshold
                if start_page + chunk_size >= total_pages - remainder_threshold:
                    end_page = total_pages  # Include all remaining pages in the last chunk

                chunk_text = ''
                print(f"Processing pages {start_page + 1} to {end_page}")
                
                for page_num in tqdm(range(start_page, end_page)):
                    page_text_query_template = "select text from doctext where id ='{doc_id}-{page_num}';"
                    page_text_query = page_text_query_template.format(doc_id=doc_id, page_num=page_num)
                    text = self.text_db.execute_query(page_text_query)
                    text = text[0]['text']
                    chunk_text += text
                all_texts.append(chunk_text)
                
                if end_page == total_pages:
                    break
            
        return all_texts