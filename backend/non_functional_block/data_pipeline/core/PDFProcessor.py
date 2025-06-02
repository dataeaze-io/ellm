import os
import base64
from pdf2image import convert_from_path
from langchain_community.document_loaders import PyPDFLoader
from langchain.docstore.document import Document
import requests
from typing import List, Dict, Any
import time
from io import BytesIO

class DoclingScannedDocumentTextExtractor:
    """
    Class to extract text from scanned PDF documents using Azure OpenAI.
    """

    def __init__(self, base_url: str = "http://localhost:5001"):
        self.base_url = base_url


    def extract_pages(self, pdf_path, poll_interval: int = 2) -> Dict[str, Any]:
        """
        Extract pages from PDF stored in DB.
        """
        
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

        while True:
            status = self._check_task_status(task_id)
            if status.get("status") == "completed":
                result_pages = status.get("result", {}).get(f"{file_id}.pdf", [])

                extracted_docs = []
                for idx, page in enumerate(result_pages):
                    page_text = page.get("text", "").strip()
                    doc = Document(page_content=page_text, metadata={"page": idx})
                    extracted_docs.append(doc)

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
        extracted_texts = []
        for idx, page_image in enumerate(self.images):
            # Save the page image as a JPEG file
            image_filename = f"page_{idx + 1}.jpg"
            image_path = os.path.join(self.temp_image_dir, image_filename)
            page_image.save(image_path, "JPEG")

            # Encode the image to base64
            base64_image = self.encode_image(image_path)

            # Prepare the messages for the API call
            input_text = """You are an AI assistant for document analysis. Extract the text from the given image.
                             Extract and output only the text content visible in the image. 
                             Do not include any additional comments, explanations, or formatting in your response.
                            """

            response = self.generator.generate_response(input_text=input_text, input_image_data=base64_image)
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
    def __init__(self, generator, temp_image_dir):
        """
        Initialize the PDFProcessor with paths and Generator.
        
        :generator: Generator object to get responses from models.
        :param pdf_path: Path to the PDF file.
        :param temp_image_dir: Directory to save temporary images.
        """
        self.generator = generator
        self.temp_image_dir = temp_image_dir

    def is_scanned_pdf(self):
        """
        Determine if the PDF is a scanned document by attempting text extraction
        and checking text presence.

        :return: True if scanned, False otherwise.
        """
        try:
            # Attempt text extraction using PyPDFLoader
            loader = PyPDFLoader(self.pdf_path)
            pages = loader.load()
            if any(len(page.page_content.strip()) > 20 for page in pages):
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

    def process_with_docling_scanned_document_loader(self):
        """
        Process scanned PDFs using the Docling API.

        :return: Extracted texts from the scanned PDF.
        """
        # Assuming docling_api is a function that handles the API call
        # and returns the extracted text.
        print("Processing with Docling API", flush=True)
        extractor = DoclingScannedDocumentTextExtractor(
            base_url="http://34.171.196.17:5001"
        )

        extracted_texts = extractor.extract_pages(self.pdf_path)
        print("---------------------------------------------------------")
        print("Extracted texts from Docling API:", extracted_texts, flush=True)
        return extracted_texts
    
    def process_with_digital_pdf_loader(self):
        """
        Process digital PDFs using PyPDFLoader.

        :return: Extracted texts from the digital PDF.
        """
        loader = PyPDFLoader(self.pdf_path)
        pages = loader.load()
        # return [(idx + 1, page.page_content) for idx, page in enumerate(pages)]
        return pages
    
    def process_pdf(self, pdf_path):
        """
        Main method to process the PDF based on its type.

        :return: Extracted texts from the PDF.
        """
        self.pdf_path = pdf_path
        if self.is_scanned_pdf():
            print("Detected a scanned PDF. Using GPT-4 Vision for text extraction.")
            # return self.process_with_scanned_document_loader()
            return self.process_with_docling_scanned_document_loader() 
        else:
            print("Detected a digital PDF. Using PyPDFLoader for text extraction.")
            return self.process_with_digital_pdf_loader()
