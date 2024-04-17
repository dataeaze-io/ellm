import hashlib
import os

import requests
from typing import List, Dict, Tuple


def download_and_save_pdf(url, pdf_save_location: str) -> bool:
    """Download and save the pdf to a pdf_location."""
    try:
        # Sending a GET request to download the content of the PDF
        response = requests.get(url, stream=True)

        # Check if the request was successful (status code 200)
        if response.status_code != 200:
            return False

        # Check if the content type is PDF
        content_type = response.headers.get("Content-Type", "")
        if "application/pdf" not in content_type:
            return False

        # Check if the pdf storage location exists
        if not os.path.isdir(pdf_save_location):
            return False

        # Writing the content to a PDF file in the specified save location
        with open(pdf_save_location, "wb") as pdf_file:
            pdf_file.write(response.content)
            return True
    except requests.RequestException:
        return False
    except OSError:
        return False


def calculate_sha_hash_file(file_path):
    """Calculate the SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def calculate_sha_hash_string(string):
    # Convert the method information into a string
    method_info = f"{string}"
    # Use hashlib to generate a hash of the method information
    return hashlib.sha256(method_info.encode()).hexdigest()

def is_pdf_present(folder_path, new_pdf_path) -> bool:
    """Check if a PDF is already present in a folder based on SHA-256 hash."""
    new_pdf_hash = calculate_sha_hash_file(new_pdf_path)

    # List all files in the given folder
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        # Check only PDF files
        if os.path.isfile(file_path) and filename.lower().endswith(".pdf"):
            existing_pdf_hash = calculate_sha_hash_file(file_path)
            if new_pdf_hash == existing_pdf_hash:
                return True
    return False

def get_rbi_circulars(url: str) -> List[Tuple[str, Dict[str, str]]]:
    pass 
