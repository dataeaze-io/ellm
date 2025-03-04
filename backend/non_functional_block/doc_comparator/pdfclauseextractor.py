import os
import json
import base64
from pdf2image import convert_from_path
from backend.core.clause_extraction import ClauseExtractor
import re
from backend.non_functional_block.doc_comparator.comparedoc_prompts import CompareDocPrompts

class PDFClauseExtractor(ClauseExtractor):
    def __init__(self, generator, file_path, temp_image_dir):
        super().__init__(generator, file_path)
        self.temp_image_dir = temp_image_dir
        os.makedirs(self.temp_image_dir, exist_ok=True)
        self.images = []
        self.prompt = CompareDocPrompts()
        self.pdf_path = file_path

    @staticmethod
    def encode_image(image_path:str) -> str:
        """
        Encode an image file to a base64 string.

        :param image_path: Path to the image file.
        :return: Base64 encoded string of the image.
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def convert_pdf_to_images(self:"PDFClauseExtractor") -> None:
        """
        Convert each page of the PDF document into an image.
        """
        self.images = convert_from_path(self.pdf_path)
        
    def extract_clauses_from_images(self:"PDFClauseExtractor") -> list:
        """
        Extract clauses from each image using Azure OpenAI.

        :return: A list containing the Clause_Text strings from all pages.
        """
        clauses_list, clauses_headings, clauses_ids = [], [], []
        clause_number = 1 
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
            if response is None:
                print(f"Warning: Received None response for page {idx + 1}")
                continue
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
                        # Check if Clause_Text exists, is not None, and has content
                        if "Clause_Text" in clause and clause["Clause_Text"] is not None and clause["Clause_Text"].strip():
                            clause_id = f"clause_{clause_number}"
                            clauses_list.append(clause["Clause_Text"])
                            
                            # Use Clause_Title as heading if available, otherwise an empty string
                            heading = ""
                            if "Clause_Title" in clause and clause["Clause_Title"] is not None and clause["Clause_Title"].strip():
                                heading = clause["Clause_Title"]
                            clauses_headings.append(heading)
                            clauses_ids.append(clause_id)
                            clause_number += 1
                            

            except json.JSONDecodeError:
                # If the content is not valid JSON, you can handle the error accordingly
                print(f"Warning: Failed to parse JSON on page {idx + 1}.")
                continue

        return clauses_list, clauses_headings, clauses_ids
    
    def cleanup(self:"PDFClauseExtractor") -> None:
        """
        Remove the temporary images directory and its contents.
        """
        import shutil
        shutil.rmtree(self.temp_image_dir)

    def extract_clauses(self:"PDFClauseExtractor") -> list:
        """
        Process a PDF using the scanned document loader for clause extraction.

        :param pdf_path: Path to the PDF file.
        :return: A list containing the Clause_Text strings from each page.
        """
        print("Processing PDF with ScannedDocumentClauseExtractor",flush=True)
        self.convert_pdf_to_images()
        clauses_list, clauses_headings,clauses_ids = self.extract_clauses_from_images()
        self.cleanup()
        return clauses_list, clauses_headings, clauses_ids

