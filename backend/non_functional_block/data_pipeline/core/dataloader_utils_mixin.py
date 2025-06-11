import hashlib
import os
import shutil
import subprocess
import logging
from rich.logging import RichHandler
from backend.utils.tracer import trace
from backend.utils.tracer import trace_datapipeline

FORMAT = "%(message)s"
logging.basicConfig(
    level=logging.INFO,
    format=FORMAT,
    datefmt="[%X]",
    handlers=[RichHandler()]
)  
logger = logging.getLogger("rich")


class DataLoaderUtilsMixin:

    @trace_datapipeline(phase="data_ingestion")
    def check_doc_file(self, file_path):
        with open(file_path, 'rb') as f:
            header = f.read(8)  # read first few bytes

        if header.startswith(b'\xD0\xCF\x11\xE0'):
            logging.info("DOC file detected")
            # Check for DOC file
            return True
        
        elif header.startswith(b'\x50\x4B\x03\x04'):
            logging.info("DOCX file detected")  
            # Check for DOCX file
            with open(file_path, 'rb') as f:
                f.seek(28)
                if f.read(4) == b'word':
                    return True
        return False

    @trace_datapipeline(phase="data_ingestion")
    def convert_doc_to_pdf(self, file_path: str, doc_folder_path:str) -> str:
        """
        Converts a Word document (DOC/DOCX) to a PDF using LibreOffice in headless mode.
        Returns the file path of the converted PDF.
        """
        folder, filename = file_path.rsplit('/', 1)
        shutil.move(file_path, doc_folder_path+"/"+filename)

        output_folder = folder
        
        pdf_file_name = filename.replace('.docx', '.pdf').replace('.doc', '.pdf')
        print("!!!!!!!!!!!",output_folder, flush=True)
        print("!!!!!!!!!!!$$$$$$$$$$$",doc_folder_path+"/"+filename, flush=True)
        command = [
            'libreoffice',
            '--headless',
            "--convert-to", "pdf",
            "--outdir", output_folder,
            doc_folder_path+"/"+filename
        ]

        subprocess.run(command, check=False)
        try:
            subprocess.run(command, check=True)
            logging.info("Converted %s to %s/%s", file_path, output_folder, pdf_file_name)
            return True
        except subprocess.CalledProcessError:
            logging.error("Failed to convert %s to PDF", file_path)
            return False
    
    @trace_datapipeline(phase="data_ingestion")
    def scan_landing_destination(self, connector):
        files_to_be_processed = []
        files = connector.list_files(self.landing_folder)
        
        for file_path in files:
            filename = os.path.basename(file_path)
            if not connector.is_file_present(self.destination_folder, filename):
                files_to_be_processed.append(file_path)
        
        return files_to_be_processed

    @trace_datapipeline(phase="data_ingestion")
    def move_to_data_folder(self, file_path: str, data_folder: str) -> None:
        file_name = os.path.basename(file_path)
        new_path = os.path.join(data_folder, file_name)

        # Move the file
        shutil.copy(file_path, new_path)

    @trace_datapipeline(phase="data_ingestion")
    def calculate_sha_hash_file(self, file_path):
        """Calculate the SHA-256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    @trace_datapipeline(phase="data_ingestion")
    def calculate_sha_hash_string(self, string):
        # Convert the method information into a string
        method_info = f"{string}"
        # Use hashlib to generate a hash of the method information
        return hashlib.sha256(method_info.encode()).hexdigest()

    @trace_datapipeline(phase="data_ingestion")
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
    
    @trace_datapipeline(phase="data_ingestion")
    def extract_json(self, output):
        start_markers = ["##json format","#json format","#json","```json:", "```json", "```"]
        end_marker = "```"

        for start_marker in start_markers:
            start_index = output.lower().find(start_marker)
            if start_index != -1:
                start_index += len(start_marker)
                content_after_start = output[start_index:]
                end_index = content_after_start.find(end_marker)
                if end_index != -1:
                    result_text = content_after_start[:end_index].strip()
                    return result_text

        result_text = output
        return result_text