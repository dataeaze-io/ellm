import requests
import time
from typing import List, Dict, Any
from io import BytesIO
from tqdm import tqdm
from src.backend.non_functional_block.data_pipeline.core.abstrct_sectionextractor import AbstractSectionextractor


class DoclingSectionextractor(AbstractSectionextractor):
    """Client for the document section extraction API."""
    
    def __init__(self,config, **kwargs):
        self.config = config

        required_keys = ['connector', 'text_db']
        for key in required_keys:
            if key not in kwargs:
                raise ValueError(f"Missing required argument: '{key}' in kwargs")

        self.connector = kwargs['connector']
        self.text_db = kwargs['text_db']
        
        try:
            self.base_url = config["SECTION_EXTRACTOR"]["BASE_URL"]
        except KeyError as e:
            raise KeyError("Missing key in config: SECTION_EXTRACTOR.BASE_URL") from e
        
    def extract_section(self, metadata,file_text=None,  poll_interval: int = 2) -> Dict[str, Any]:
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
            print("Processing extract section...", flush=True)
        
            file_id =metadata['id']
            print("file_id :", file_id)
            result=self.text_db.execute_query(f"select content from docdata where id='{file_id}';")
            print("result : ",result)
            file_binary = result[0]['content']
            files  = [{"file": (f"{file_id}.pdf", BytesIO(file_binary), "application/pdf")}]
            print("files : ",files)
            task_id = self._start_extraction_task(files)
            
            # Poll for results
            while True:
                status = self._check_task_status(task_id)
                
                if status.get("status") == "completed":
                    return status.get("result", {})
                elif status.get("status") == "error":
                    raise Exception(f"Extraction failed: {status.get('message')}")
                
                time.sleep(poll_interval)
        except Exception as e:
            print("Error occured inside extract_section method - ",str(e))
    
    def _start_extraction_task(self, file_paths: List[str]) -> str:
        """Upload files and start extraction task."""
        files = []
        try:
            for path in file_paths:
                files.append(('files', path['file']))

            
            print("self.base_url : ",self.base_url)
            response = requests.post(
                f"{self.base_url}/extract-sections/",
                files=files
            )
            response.raise_for_status()
            result = response.json()
            print("response : ",response)
            if "error" in result:
                raise Exception(result["error"])
            
            return result["task_id"]
        finally:
            # Close all opened files
            for file_tuple in files:
                if len(file_tuple) > 1 and hasattr(file_tuple[1], 'close'):
                    file_tuple[1].close()
    
    def _check_task_status(self, task_id: str) -> Dict[str, Any]:
        """Check the status of an extraction task."""
        response = requests.get(f"{self.base_url}/tasks/{task_id}")
        response.raise_for_status()
        return response.json()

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