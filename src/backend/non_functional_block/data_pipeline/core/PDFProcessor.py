import os
import base64
from pdf2image import convert_from_path
from langchain_community.document_loaders import PyPDFLoader
from langchain.docstore.document import Document
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger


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

    @trace_datapipeline(phase="data_ingestion")
    @staticmethod
    def encode_image(image_path):
        """
        Encode an image file to a base64 string.

        :param image_path: Path to the image file.
        :return: Base64 encoded string of the image.
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    @trace_datapipeline(phase="data_ingestion")
    def convert_pdf_to_images(self):
        """
        Convert each page of the PDF document into an image.
        """
        self.images = convert_from_path(self.pdf_path)

    @trace_datapipeline(phase="data_ingestion")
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

    @trace_datapipeline(phase="data_ingestion")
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

    @trace_datapipeline(phase="data_ingestion")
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

    @trace_datapipeline(phase="data_ingestion")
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

    @trace_datapipeline(phase="data_ingestion")
    def process_with_digital_pdf_loader(self):
        """
        Process digital PDFs using PyPDFLoader.

        :return: Extracted texts from the digital PDF.
        """
        loader = PyPDFLoader(self.pdf_path)
        pages = loader.load()
        # return [(idx + 1, page.page_content) for idx, page in enumerate(pages)]
        return pages
    
    @trace_datapipeline(phase="data_ingestion")
    def process_pdf(self, pdf_path):
        """
        Main method to process the PDF based on its type.

        :return: Extracted texts from the PDF.
        """
        self.pdf_path = pdf_path
        if self.is_scanned_pdf():
            logger.bind(phase="data_ingestion").info("Detected a scanned PDF. Using GPT-4 Vision for text extraction.")
            print("Detected a scanned PDF. Using GPT-4 Vision for text extraction.")
            return self.process_with_scanned_document_loader()
        else:
            logger.bind(phase="data_ingestion").info("Detected a digital PDF. Using PyPDFLoader for text extraction.")
            print("Detected a digital PDF. Using PyPDFLoader for text extraction.")
            return self.process_with_digital_pdf_loader()
