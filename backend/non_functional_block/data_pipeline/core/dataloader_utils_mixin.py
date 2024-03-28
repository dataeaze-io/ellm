import hashlib
import os
import shutil
from langchain.prompts import PromptTemplate

class DataLoaderUtilsMixin:

    def scan_landing_destination(self):
        files_to_be_processed = []
        for filename in os.listdir(self.landing_folder):
            file_path = os.path.join(self.landing_folder, filename)
            # Check only PDF files
            if os.path.isfile(file_path) and filename.lower().endswith(".pdf"):
                status = self.is_file_present(
                    data_folder=self.destination_folder , landing_pdf=file_path
                )
                if not status:
                    files_to_be_processed.append(file_path)
        return files_to_be_processed

    def move_to_data_folder(self, file_path: str, data_folder: str) -> None:
        file_name = os.path.basename(file_path)
        new_path = os.path.join(data_folder, file_name)

        # Move the file
        shutil.copy(file_path, new_path)

    def calculate_sha_hash_file(self, file_path):
        """Calculate the SHA-256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def calculate_sha_hash_string(self, string):
        # Convert the method information into a string
        method_info = f"{string}"
        # Use hashlib to generate a hash of the method information
        return hashlib.sha256(method_info.encode()).hexdigest()

    def is_file_present(self, data_folder: str, landing_pdf: str) -> bool:
        """Check if a PDF is already present in a folder based on SHA-256 hash."""
        new_pdf_hash = self.calculate_sha_hash_file(landing_pdf)

        # List all files in the given folder
        for filename in os.listdir(data_folder):
            file_path = os.path.join(data_folder, filename)
            # Check only PDF files
            if os.path.isfile(file_path) and filename.lower().endswith(".pdf"):
                existing_pdf_hash = self.calculate_sha_hash_file(file_path)
                if new_pdf_hash == existing_pdf_hash:
                    return True
        return False

    def extract_json(self, output):
        start_marker = "```json"
        end_marker = "```"
        start_index = output.lower().find(start_marker)
        if start_index != -1:
            start_index += len(start_marker)
            content_after_start = output[start_index:]
            end_index = content_after_start.find(end_marker)
            if end_index != -1:
                result_text = content_after_start[:end_index].strip()
            else:
                result_text = "The end of the JSON object was not found in the text."
        else:
            result_text = "The term '```json' was not found in the text."

        return result_text