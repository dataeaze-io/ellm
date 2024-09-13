from pathlib import Path
import pandas as pd
from azure.storage.blob import BlobServiceClient, ContentSettings
from azure.core.exceptions import ResourceExistsError
import pickle
import io
import os
import json
import fitz
from tqdm import tqdm
from langchain_core.documents import Document
import tempfile
from datasets import load_from_disk


# from backend.non_functional_block.data_pipeline.core.abstract_connector import AbstractConnector

class AzurestoreConnector():
    def __init__(self, config):
        self.config = config
        
        self.connection_string = self.config[self.config["DESTINATION_TYPE"]]["CONNECTION_STRING"]
        self.blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
        
        self.container_name = self.config[self.config["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"]
        self.container_client = self.blob_service_client.get_container_client(self.container_name)
        
        csv_file_name = self.config[self.config["DESTINATION_TYPE"]]["CSV_FILE_NAME"]
        self.csv_file_name = self.ensure_csv_extension(csv_file_name)
        
        self.embedding_file = self.config[self.config["DESTINATION_TYPE"]]["EMBEDDING_FOLDER"]
        self.embedding_file_path = self.container_name + "/" + self.config[self.config["DESTINATION_TYPE"]]["EMBEDDING_FOLDER"]

        self.pdf_folder_name = self.config[self.config["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]
        self.landing_folder_path = self.container_name + "/" + self.pdf_folder_name
        self.processed_pdf_folder_name = self.config[self.config["DESTINATION_TYPE"]]["PROCESSED_PDF_FOLDER"]
        self.processed_pdf_folder_path = self.container_name + "/" + self.config[self.config["DESTINATION_TYPE"]]["PROCESSED_PDF_FOLDER"]

        self.master_pdf_section_name = self.config[self.config["DESTINATION_TYPE"]]["MASTER_PDF_SECTION_NAME"]
        self.master_pdf_section_path = self.container_name + "/" +  self.master_pdf_section_name
        print("!!!!!123",self.landing_folder_path, flush=True)
        self.create_folder_if_not_exists(self.landing_folder_path)
        self.create_folder_if_not_exists(self.processed_pdf_folder_path) 
        self.create_folder_if_not_exists(self.master_pdf_section_path)

    def ensure_csv_extension(self, filename):
        if not filename.lower().endswith('.csv'):
            filename += '.csv'
        return filename
    
    def path_exists(self, path):
        blob_client = self.container_client.get_blob_client(path)
        return blob_client.exists()
    
    def read_csv(self):
        blob_client = self.container_client.get_blob_client(self.csv_file_name)
        if not blob_client.exists():
            raise FileNotFoundError(f"The file {self.csv_file_name} does not exist in the container.")
        
        stream_downloader = blob_client.download_blob()
        csv_data = stream_downloader.readall()
        return pd.read_csv(io.BytesIO(csv_data))
    
    def get_pdf_first_page(self, file_path):
        try:
            blob_client = self.container_client.get_blob_client(file_path)
            blob_data = blob_client.download_blob()
            pdf_content = blob_data.readall()
            pdf_stream = io.BytesIO(pdf_content)
            doc = fitz.open(stream=pdf_stream, filetype="pdf")
            full_text = ""
            
            # for page_num in range(doc.page_count):
            page = doc.load_page(0)
            text = page.get_text()
            full_text += text

        except Exception as e:
            print("An error occurred:", e)
            full_text = ""
        finally:
            doc.close()
        return full_text
    
    def get_pdf_text(self, file_path: str) -> str:
        try:
            blob_client = self.container_client.get_blob_client(file_path)
            blob_data = blob_client.download_blob()
            pdf_content = blob_data.readall()
            pdf_stream = io.BytesIO(pdf_content)
            doc = fitz.open(stream=pdf_stream, filetype="pdf")
            full_text = ""
            
            for page_num in range(doc.page_count):
                    page = doc.load_page(page_num)
                    text = page.get_text()
                    full_text += text

        except Exception as e:
            print("An error occurred:", e)
            full_text = ""
        finally:
            doc.close()
        return full_text

    
    def save_csv(self, df, mode='w', header=True):
        blob_client = self.container_client.get_blob_client(self.csv_file_name)
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, mode=mode, header=header, index=False)
        csv_buffer.seek(0)  # Reset buffer position
        blob_client.upload_blob(csv_buffer.getvalue(), overwrite=True)
    
    def get_destination_folder_path(self):
        return self.landing_folder_path
    
    def get_destination_pdf_folder_path(self):
        return self.landing_folder_path
    
    def get_processed_pdf_folder_path(self):
        return self.processed_pdf_folder_path
    
    def get_csv_file_path(self):
        return self.csv_file_name
    
    def create_folder_if_not_exists(self, folder_path):
        container_name, blob_path = self._parse_container_and_path(folder_path)
        
        # Create the container if it does not exist
        try:
            container_client = self.blob_service_client.get_container_client(container_name)
            container_client.create_container()
            print(f"Container '{container_name}' created successfully.")
        except ResourceExistsError:
            print(f"Container '{container_name}' already exists.")
        except Exception as e:
            print(f"Failed to create container '{container_name}': {e}")
            return
        
        # Create a dummy blob to simulate the folder if the path is for a folder
        if blob_path and not self._is_file(blob_path):
            self._create_simulated_folder(container_name, blob_path)
        else:
            self._create_empty_file(container_name, blob_path)

    def _parse_container_and_path(self, folder_path):
        # Extract container name and blob path (which could be a folder or file)
        parts = folder_path.split('/', 1)
        if len(parts) == 2:
            return parts[0], parts[1]  # Container name and blob path
        else:
            return folder_path, None  # Only container name

        
    def _create_simulated_folder(self, container_name, folder_path):
        # Create a dummy blob to simulate a folder
        blob_client = self.blob_service_client.get_blob_client(container_name, f"{folder_path.rstrip('/')}/.dummy")
        try:
            blob_client.upload_blob(b"", overwrite=True)
            print(f"Folder '{folder_path}' created in container '{container_name}' successfully.")
        except ResourceExistsError:
            print(f"Folder '{folder_path}' already exists in container '{container_name}'.")
        except Exception as e:
            print(f"Failed to create folder '{folder_path}' in container '{container_name}': {e}")

    def _create_empty_file(self, container_name, file_path):
        # Create an empty blob to simulate an empty file
        blob_client = self.blob_service_client.get_blob_client(container_name, file_path)
        try:
            blob_client.upload_blob(b"", overwrite=True)
            print(f"File '{file_path}' created in container '{container_name}' successfully.")
        except ResourceExistsError:
            print(f"File '{file_path}' already exists in container '{container_name}'.")
        except Exception as e:
            print(f"Failed to create file '{file_path}' in container '{container_name}': {e}")

    def _is_file(self, path):
        # Determine if the path is a file or folder
        return '.' in os.path.basename(path)
    

    def upload_pdf(self, file_path):
        blob_client = self.container_client.get_blob_client(f"{self.landing_folder_path}/{Path(file_path).name}")
        with open(file_path, "rb") as data:
            blob_client.upload_blob(data, overwrite=True)
    
    def download_pdf(self, blob_name, download_path):
        blob_client = self.container_client.get_blob_client(f"{self.landing_folder_path}/{blob_name}")
        with open(download_path, "wb") as download_file:
            download_file.write(blob_client.download_blob().readall())

    def save_pdf(self, response, pdf_save_location):
        # Extract container name and blob path from the given save location
        container_name, blob_path = pdf_save_location.split('/', 1)  # Split only on the first '/'
        
        # Save the PDF in the specified folder within the container
        self.upload_pdf_from_bytes(response, blob_path, container_name)

    def save_json(self, all_sections, file_location):
        # Extract container name and blob path from the given save location
        container_name, blob_path = file_location.split('/', 1)  # Split only on the first '/'

        try:
            # Convert the JSON data to a bytes object
            json_bytes = json.dumps(all_sections, indent=4).encode('utf-8')

            # Get the blob client using the full path of the blob within the container
            blob_client = self.blob_service_client.get_blob_client(container=container_name, blob=blob_path)
            blob_client.upload_blob(json_bytes, overwrite=True)

            print(f"Uploaded JSON to blob '{blob_path}' in container '{container_name}'.")
        except Exception as e:
            print(f"Failed to upload JSON to blob '{blob_path}' in container '{container_name}': {e}")


    def upload_pdf_from_bytes(self, pdf_bytes: bytes, blob_name: str, container_name: str):
        """Upload a PDF to Azure Blob Storage from bytes."""
        try:
            # Get the blob client using the full path of the blob within the container
            blob_client = self.blob_service_client.get_blob_client(container=container_name, blob=blob_name)
            blob_client.upload_blob(pdf_bytes, overwrite=True)
            print(f"Uploaded PDF to blob '{blob_name}' in container '{container_name}'.")
        except Exception as e:
            print(f"Failed to upload PDF to blob '{blob_name}' in container '{container_name}': {e}")


    # def save_pdf(self, response, pdf_save_location):
    #     # blob_name = Path(pdf_save_location).name
    #     blob_name = str(Path(pdf_save_location))
    #     self.upload_pdf_from_bytes(response.content, blob_name)
    
    # def upload_pdf_from_bytes(self, pdf_bytes: bytes, blob_name: str):
    #     """Upload a PDF to Azure Blob Storage from bytes."""
    #     try:
    #         blob_client = self.container_client.get_blob_client(blob_name)
    #         blob_client.upload_blob(pdf_bytes, overwrite=True)
    #         print(f"Uploaded PDF to blob '{blob_name}' in container '{self.container_name}'.")
    #     except Exception as e:
    #         print(f"Failed to upload PDF to blob '{blob_name}': {e}")

############
    def get_files_to_be_processed(self):
        blob_list = self.container_client.list_blobs(name_starts_with=self.pdf_folder_name)
        files_to_be_processed = []
        for blob in blob_list:
            if blob.name.endswith(".pdf"):
                files_to_be_processed.append(blob.name)
        return files_to_be_processed
    
    def get_metadatas_to_be_processed(self, files_to_be_processed):
        blob_client = self.container_client.get_blob_client(self.csv_file_name)
        blob_data = blob_client.download_blob()
        csv_data = blob_data.content_as_text()
        df = pd.read_csv(pd.io.common.StringIO(csv_data))
        master_directions_dic = df.to_dict(orient="records")
        metadata_dict = {m["id"]: m for m in master_directions_dic}

        metas_to_be_processed = []
        files_matched = []

        for f in files_to_be_processed:
            file_id = os.path.splitext(os.path.basename(f))[0]
            metadata = metadata_dict.get(file_id)
            
            if metadata is not None:
                files_matched.append(f)
                metas_to_be_processed.append(metadata)
            else:
                print(f"Warning: No metadata found for file '{f}' with id '{file_id}'")

        return files_matched,metas_to_be_processed





###########

    def read_pdf_pages(self, pdf_path):
        print("pdfpages", pdf_path, flush=True)
        blob_client = self.container_client.get_blob_client(pdf_path)
        blob_data = blob_client.download_blob()
        pdf_content = blob_data.readall()
        pdf_stream = io.BytesIO(pdf_content)
        # Open the PDF from the in-memory stream
        pdf_document = fitz.open(stream=pdf_stream, filetype="pdf")
        # Extract pages
        pages_blob = []
        for page_num in range(len(pdf_document)):
            page = pdf_document.load_page(page_num)
            text = page.get_text()  # Extract text from the page
            pages_blob.append(text)  # Add text to the list, or modify based on your Document class

        # Close the PDF document to free memory
        pdf_document.close()
        pages = [Document(page_content=page, metadata={"page":i})for i, page in enumerate(pages_blob)]
        return pages
    
    def get_pdf_as_binary(self, pdf_path):
        blob_client = self.container_client.get_blob_client(pdf_path)
        blob_data = blob_client.download_blob()
        pdf_content = blob_data.readall()
        del blob_data
        return pdf_content



############
    def move_file_to_destination_folder(self, file_path):
        # Get the source and destination blob clients
        source_blob_name = file_path
        destination_blob_name = self.processed_pdf_folder_name + "/" + os.path.basename(file_path)
        source_blob_client = self.container_client.get_blob_client(source_blob_name)
        destination_blob_client = self.container_client.get_blob_client(destination_blob_name)

        try:
            # Start the copy operation
            copy_status = destination_blob_client.start_copy_from_url(source_blob_client.url)
            print(f"Copy initiated. Status: {copy_status['copy_status']}")

            source_blob_client.delete_blob()
            print(f"Blob moved from {source_blob_name} to {destination_blob_name}")
            
        except Exception as e:
            print(f"An error occurred during the move operation: {e}")

    def list_files(self, folder_path):
            blob_list = self.container_client.list_blobs(name_starts_with=folder_path)
            return [blob.name for blob in blob_list if blob.name.lower().endswith(".pdf")]

    def is_file_present(self, destination_folder, landing_pdf):
        blob_client = self.container_client.get_blob_client(destination_folder + "/" + landing_pdf)
        return blob_client.exists()

#######################
    def file_exist(self, file):
        blob_client = self.container_client.get_blob_client(file)
        return blob_client.exists()

    def save_embeddings(self, dataset):
        blob_client = self.container_client.get_blob_client(self.embedding_file)
        # Serialize the dataset using pickle
        buffer = io.BytesIO()
        pickle.dump(dataset, buffer)
        buffer.seek(0)
        blob_client.upload_blob(buffer, overwrite=True)

    def get_embedding(self, folder_name):

        with tempfile.TemporaryDirectory() as temp_dir:
            blobs = self.container_client.list_blobs(name_starts_with=folder_name)
            
            for blob in blobs:
                if not (blob.name.endswith('.zip') or blob.name.endswith('.pkl')):
                    print(f"Name: {blob.name}")
                    relative_path = os.path.relpath(blob.name, folder_name)
                    file_path = os.path.join(temp_dir, relative_path)
                    
                    os.makedirs(os.path.dirname(file_path), exist_ok=True)
                    
                    blob_client = self.container_client.get_blob_client(blob.name)
                    with open(file_path, "wb") as file:
                        file.write(blob_client.download_blob().readall())

            dataset = load_from_disk(temp_dir)
    
        return dataset
    
    def process_long_pdf_in_chunks(self, file_path, chunk_size=25, remainder_threshold=10):
        all_texts = []
        blob_client = self.container_client.get_blob_client(file_path)
        # Download the PDF blob to an in-memory bytes buffer
        blob_data = blob_client.download_blob()
        pdf_content = blob_data.readall()
        pdf_stream = io.BytesIO(pdf_content)
        
        # Open the PDF document from the in-memory stream
        pdf_document = fitz.open(stream=pdf_stream, filetype="pdf")
        
        total_pages = pdf_document.page_count
        
        if total_pages <= chunk_size + remainder_threshold:
            # Process all pages at once if the total pages are within the threshold
            all_text = ''
            for page_num in tqdm(range(total_pages)):
                page = pdf_document[page_num]
                # Get text from the page
                text = page.get_text()
                all_text += text
            all_texts.append(all_text)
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
                    page = pdf_document[page_num]
                    # Get text from the page
                    text = page.get_text()
                    chunk_text += text
                all_texts.append(chunk_text)
                
                if end_page == total_pages:
                    break
        # Close the PDF document to free up memory
        pdf_document.close()
        
        return all_texts
    
    def initialize_checkpoint_file(self, checkpoint_file):
        """Create an empty blob as a checkpoint file if it doesn't exist."""
        try:
            blob_client = self.container_client.get_blob_client(checkpoint_file)
            if not blob_client.exists():
                # Create an empty blob
                blob_client.upload_blob(b"", overwrite=True)
                print(f"Created an empty checkpoint blob at '{checkpoint_file}' in container '{self.container_name}'.")
            else:
                print(f"Checkpoint blob '{checkpoint_file}' already exists in container '{self.container_name}'.")
        except Exception as e:
            print(f"Failed to create checkpoint blob '{checkpoint_file}' in container '{self.container_name}': {e}")


    def is_doc_id_processed(self, doc_id, checkpoint_file):
        """Check if the doc_id is already processed in the checkpoint blob."""
        try:
            # Get the blob client
            blob_client = self.container_client.get_blob_client(checkpoint_file)
            
            # Check if the blob exists
            if not blob_client.exists():
                return False
            
            # Download the blob content
            blob_data = blob_client.download_blob().readall()
            processed_ids = blob_data.decode('utf-8').splitlines()

            # Check if the doc_id is in the list of processed IDs
            return doc_id in processed_ids
        
        except Exception as e:
            print(f"Failed to check doc_id in blob '{checkpoint_file}' in container '{self.container_name}': {e}")
            return False
        
    def mark_doc_id_as_processed(self, doc_id, checkpoint_file):
        """
        Mark the doc_id as processed by appending it to the checkpoint blob.
        If the blob doesn't exist, it will be created.
        """
        try:
            # Get the blob client
            blob_client = self.container_client.get_blob_client(checkpoint_file)
            
            doc_id_line = f"{doc_id}\n"
            
            if blob_client.exists():
                # If the blob exists, append the new doc_id
                existing_data = blob_client.download_blob().readall().decode('utf-8')
                updated_data = existing_data + doc_id_line
            else:
                # If the blob doesn't exist, start with the new doc_id
                updated_data = doc_id_line
            
            # Upload the updated data, overwriting the existing blob
            blob_client.upload_blob(
                updated_data.encode('utf-8'),
                overwrite=True,
                content_settings=ContentSettings(content_type='text/plain')
            )
            
            print(f"Marked doc_id '{doc_id}' as processed in blob '{checkpoint_file}' within container '{self.container_name}'.")
        
        except Exception as e:
            print(f"Failed to mark doc_id '{doc_id}' as processed in blob '{checkpoint_file}' within container '{self.container_name}': {e}")