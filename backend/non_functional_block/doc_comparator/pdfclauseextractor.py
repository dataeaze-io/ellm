import os
import json
import base64
import importlib
from pdf2image import convert_from_path
from bs4 import BeautifulSoup
from docx import Document
import mammoth
import logging
from backend.core.clause_extraction import ClauseExtractor
import re
import numpy as np
from backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts
from langchain.docstore.document import Document

class PDFClauseExtractor(ClauseExtractor):
    def __init__(self, generator, file_path, temp_image_dir):
        super().__init__(generator, file_path)
        self.temp_image_dir = temp_image_dir
        os.makedirs(self.temp_image_dir, exist_ok=True)
        self.images = []
        self.prompt = CompareDocPrompts()
        self.pdf_path = file_path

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
        
    def extract_clauses_from_images(self):
        """
        Extract clauses from each image using Azure OpenAI.

        :return: A list containing the Clause_Text strings from all pages.
        """
        extracted_clause_list = []
        extracted_heading_list = []    

        print("in extract_clauses_from_images",flush=True)
        for idx, page_image in enumerate(self.images):
            # Save the page image as a JPEG file
            image_filename = f"page_{idx + 1}.jpg"
            image_path = os.path.join(self.temp_image_dir, image_filename)
            page_image.save(image_path, "JPEG")

            # Encode the image to base64
            base64_image = self.encode_image(image_path)

            # Combine system prompt and user prompt
            input_text = f"{self.prompt.SYSTEM_PROMPT}\n{self.prompt.USER_PROMPT}"

            # Make a call to the generator, passing clause-extraction prompts
            response = self.generator.generate_response(input_text=input_text, input_image_data=base64_image)

            # Remove the "json" prefix if it exists
            cleaned_content = response.strip().replace("json", "").strip()
            cleaned_content = cleaned_content.strip().replace("```", "")#.strip()
  
            # Remove '/' and '\\' before converting to JSON
            cleaned_content = re.sub(r"[/\\]", "", cleaned_content)
    
            # Convert string to JSON format manually
            json_output = re.sub(r"\n\s*", "", cleaned_content)  # Removing unnecessary new lines and spaces


            try:
                data = json.loads(json_output)
                # Extract all Clause_Text fields and append them
                if "Clauses" in data and isinstance(data["Clauses"], list):
                    for clause in data["Clauses"]:
                        if "Clause_Text" in clause:
                            single_clause= clause["Clause_Text"]
                            extracted_clause_list.append(single_clause)
                        if "Clause_Title" in clause:
                            single_heading = clause["Clause_Title"]
                            extracted_heading_list.append(single_heading)

            except json.JSONDecodeError:
                # If the content is not valid JSON, you can handle the error accordingly
                print(f"Warning: Failed to parse JSON on page {idx + 1}.")
                continue

        return extracted_clause_list,extracted_heading_list
    
    def cleanup(self):
        """
        Remove the temporary images directory and its contents.
        """
        import shutil
        shutil.rmtree(self.temp_image_dir)

    def extract_clauses(self):
        """
        Process a PDF using the scanned document loader for clause extraction.

        :param pdf_path: Path to the PDF file.
        :return: A list containing the Clause_Text strings from each page.
        """
        print("Processing PDF with ScannedDocumentClauseExtractor",flush=True)
        self.convert_pdf_to_images()
        extracted_clause_list, extracted_heading_list = self.extract_clauses_from_images()
        self.cleanup()
        return extracted_clause_list, extracted_heading_list

