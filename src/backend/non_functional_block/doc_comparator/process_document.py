import os
import re
import logging
from datetime import datetime
from typing import Union, Tuple
import xxhash
import subprocess
import tempfile
from src.backend.utils.document_db_utils import DocumentDBUtils

class ProcessDocument:
    def __init__(self,text_db, cfg, connector):
        self.text_db = text_db
        self.cfg = cfg
        self.connector = connector
        self.upload_folder_path = self.cfg["DOCCOMPARE"]["UPLOAD_FOLDER"]
        self.db_utils = DocumentDBUtils(text_db)
        
    def process_document(
        self: "ProcessDocument",
        doc_id: str,
        content: Union[str, bytes],
        doc_name: str,
        folder_path: str,
        current_time: datetime,
        username: str,
        task_id: str
        ) -> Tuple[str, object]:
        """
        Processes a single document by validating, converting if needed, and storing it in the database.
        If the document already exists (determined by its doc_id), returns existing information.
        For new documents, extracts text content and inserts the document into the database.

        Returns:
            Tuple[str, object]:
                - Status message about the document processing
                - Database entry for the document if newly added, otherwise None
        """
        # Validate document ID
        if not self._is_valid_doc_id(doc_id):
            raise ValueError("Invalid document ID format")
        
        # Determine file extension based on content
        file_extension = self._get_file_extension(content)
        is_pdf = file_extension.lower() == '.pdf'
        is_word = file_extension.lower() in ['.doc', '.docx']

        if not is_pdf and not is_word:
            raise ValueError(f"Unsupported file type for {doc_name}: {file_extension}")

        content_bytes = None
        document_text = ""
        temp_pdf_path = None

        try:
            if is_word:
                with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as word_temp:
                    word_temp.write(content)
                    word_temp_path = word_temp.name

                temp_pdf_path = self._convert_word_to_pdf(word_temp_path, tempfile.gettempdir())

                with open(temp_pdf_path, 'rb') as pdf_file:
                    content_bytes = pdf_file.read()

                doc_name = os.path.splitext(doc_name)[0] + '.pdf'
                file_extension = '.pdf'
                is_pdf = True
            else:
                content_bytes = content if isinstance(content, bytes) else self.get_content(content)

                with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
                    temp_file.write(content_bytes)
                    temp_pdf_path = temp_file.name

            if self.db_utils.get_existing_binary(doc_id):
                return f"{doc_name} already exists in the database.", None

            if is_pdf:
                document_text = self.connector.get_pdf_text(temp_pdf_path)

            doc_row = dict(
                document_id=doc_id,
                document_name=doc_name,
                binarycontent=content_bytes,
                uploaded_at=current_time,
                uploader_name=username,
                textcontent=document_text
            )

            doc_data = self.text_db.DocCompare(**doc_row)
            self.db_utils.commit_session(doc_data)

            return f"{doc_name} processed and added to database.", doc_data

        finally:
            # Cleanup
            if temp_pdf_path and os.path.exists(temp_pdf_path):
                os.remove(temp_pdf_path)
            if is_word and os.path.exists(word_temp_path):
                os.remove(word_temp_path)
    
    def _convert_word_to_pdf(self, input_file: str, upload_folder) -> str:
        """
        Converts a Word document (DOC/DOCX) to a PDF using LibreOffice in headless mode.
        Returns the file path of the converted PDF.
        """
        output_folder = upload_folder
        command = [
            'libreoffice',
            '--headless',
            "--convert-to", "pdf",
            "--outdir", output_folder,
            input_file
        ]

        subprocess.run(command, check=False)
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        pdf_file = os.path.join(output_folder, f"{base_name}.pdf")
        logging.info(f"Converted {input_file} to {pdf_file}")
        return pdf_file

    def _is_valid_doc_id(self, doc_id: str) -> bool:
        """Validate document ID format (assume xxHash output, 16 hex characters)."""
        return bool(re.match(r'^[a-fA-F0-9]{16}$', doc_id))

    def _get_file_extension(self: "ProcessDocument", content: Union[str, bytes]) -> str:
        """
        Determines the file extension based on the content.
        For bytes, simple magic number checks are used.
        """
        if isinstance(content, str):
            _, ext = os.path.splitext(content)
            return ext if ext else ''
        elif isinstance(content, bytes):
            if content.startswith(b'%PDF'):
                return '.pdf'
            elif content.startswith(b'PK'):
                return '.docx'
            elif content.startswith(b'D0CF11E0'):
                return '.doc'
            else:
                return ''
        return ''

    def get_content(self: "ProcessDocument", doc: Union[str, bytes]) -> bytes:
        if isinstance(doc, bytes):
            return doc
        content = doc.read()
        if hasattr(doc, 'seek'):
            doc.seek(0)
        return content

    def calculate_fast_hash(self: "ProcessDocument", content: Union[str, bytes]) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        elif not isinstance(content, bytes):
            content = str(content).encode("utf-8")
        return xxhash.xxh64(content).hexdigest()
    
    # Sanitize subject names for use as filenames
    def sanitize_filename(self,subject):
        """Sanitize subject to be used as filename"""
        if not subject or subject.strip() == "":
            return "untitled_document"
        
        # Remove or replace invalid filename characters
        # Keep alphanumeric, spaces, hyphens, underscores, and periods
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', subject.strip())
        
        # Replace multiple spaces/underscores with single underscore
        sanitized = re.sub(r'[_\s]+', '_', sanitized)
        
        # Limit length to avoid filesystem issues
        max_length = 200
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length].rstrip('_')
        
        return sanitized if sanitized else "untitled_document"
    
    
# Create mock file objects that mimic uploaded files
class MockFileStorage:
    def __init__(self, stream, filename, content_type):
        self.stream = stream
        self.filename = filename
        self.content_type = content_type
    
    def read(self, size=-1):
        return self.stream.read(size)
    
    def seek(self, position, whence=0):
        return self.stream.seek(position, whence)
    
    def tell(self):
        return self.stream.tell()
    
    def close(self):
        return self.stream.close()