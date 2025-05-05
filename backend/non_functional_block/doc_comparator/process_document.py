import os
import re
import logging
from datetime import datetime
from typing import Union, Tuple, Optional
import xxhash
from sqlmodel import Session
import subprocess

class ProcessDocument:
    def __init__(self,text_db, cfg, connector):
        self.text_db = text_db
        self.cfg = cfg
        self.connector = connector
        self.upload_folder_path = self.cfg["DOCCOMPARE"]["UPLOAD_FOLDER"]
    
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

        # For new documents, if it's a Word file, convert it to PDF first.
        if is_word:
            # Write original Word content to a temporary file
            safe_filename = f"{self._sanitize_filename(doc_id)}{file_extension}"
            word_file_path = os.path.join(folder_path, safe_filename)
            
            with open(word_file_path, 'wb') as f:
                f.write(content)

            # Convert Word to PDF using LibreOffice
            pdf_file_path = self._convert_word_to_pdf(word_file_path, self.upload_folder_path)
            
            # Read the converted PDF content
            with open(pdf_file_path, 'rb') as f:
                content_bytes = f.read()

            # Update variables to process the PDF version
            is_pdf = True
            file_extension = '.pdf'
            doc_name = os.path.splitext(doc_name)[0] + '.pdf'
            temp_file_path = pdf_file_path
        else:
            # Handle PDF: for strings, get content from file, for bytes use directly
            if isinstance(content, bytes):
                content_bytes = content
            else:
                content_bytes = self.get_content(content)
                
            # Write PDF to a temporary file for text extraction
            safe_filename = f"{self._sanitize_filename(doc_id)}{file_extension}"
            temp_file_path = os.path.join("/tmp", safe_filename)
            with open(temp_file_path, 'wb') as f:
                f.write(content_bytes)

        # Check if the document already exists in the database
        existing_binary = self.get_existing_binary(doc_id)
        if existing_binary:
            status_message = f"{doc_name} already exists in the database."
            return status_message, None
        else:
            # Process text content from the temporary file
            if is_pdf:
                document_text = self.connector.get_pdf_text(temp_file_path)
            else:
                document_text = ""
            
            # Prepare data for database insertion
            doc_row = dict(
                document_id=doc_id,
                document_name=doc_name,
                binarycontent=content_bytes,
                uploaded_at=current_time,
                uploader_name=username,
                textcontent=document_text
            )
        
            doc_data = self.text_db.DocCompare(**doc_row)
            if doc_data:
                self.commit_session(doc_data)
        
            status_message = f"{doc_name} processed and added to database."
            return status_message, doc_data
    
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

    def _sanitize_filename(self, filename: str) -> str:
        """Remove any potentially dangerous characters from the filename."""
        return re.sub(r'[^a-zA-Z0-9\-_]', '', filename)

    def _secure_read_file(self, file_path: str) -> bytes:
        with open(file_path, 'rb') as f:
            return f.read()
    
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
    
    def get_existing_binary(self: "ProcessDocument", doc_id: str) -> Optional[bytes]:
        query = """
            SELECT binarycontent
            FROM DocCompare
            WHERE document_id = :document_id
            LIMIT 1;
        """
        result = self.text_db.execute_query(query, {'document_id': doc_id})
        if result:
            return result[0]['binarycontent']
        return None

    def calculate_fast_hash(self: "ProcessDocument", content: Union[str, bytes]) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        elif not isinstance(content, bytes):
            content = str(content).encode("utf-8")
        return xxhash.xxh64(content).hexdigest()
    
    def commit_session(self: "ProcessDocument", data) -> bool:
        with Session(self.text_db.engine) as session:
            session.add(data)
            try:
                session.commit()
                print("commit successful", flush=True)
                return True
            except Exception as e:
                session.rollback()
                logging.error(f"Error committing session: {e}", exc_info=True)
                return False
    