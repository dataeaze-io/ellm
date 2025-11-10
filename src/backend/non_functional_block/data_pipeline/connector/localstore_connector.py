from pathlib import Path
import pandas as pd
from tqdm import tqdm
import json
import os
import fitz
import shutil

from src.backend.non_functional_block.data_pipeline.core.abstract_connector import AbstractConnector
from src.backend.core.handler import generator_handler,relationaldb_handler
from src.backend.non_functional_block.data_pipeline.core.PDFProcessor import PDFProcessor
from dynaconf import Dynaconf
from langchain_core.documents import Document
from src.backend.core.subscription_handler import SubscriptionHandlerFactory

class LocalstoreConnector(AbstractConnector):
    def __init__(self,config,subscription_handler, **kwargs):
        self.config = config
        self.app_platform_config = Dynaconf(settings_files=[self.config["DATA_INGESTION"]["CONFIG_FILE"], self.config["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])
        self.text_db = relationaldb_handler(config=self.app_platform_config)

        self.subscription_handler = subscription_handler
        if not subscription_handler:
            self.subscription_handler = SubscriptionHandlerFactory.create_handler(
                config=self.app_platform_config,
                text_db=self.text_db,
                session={"email":"data-ingestion"}
            )
        
        self.generator = generator_handler(
            config=self.app_platform_config, 
            subscription_handler=self.subscription_handler
        )
        self.pdf_processor = PDFProcessor(self.generator, temp_image_dir=self.config['LOCALSTORE']["TEMP_IMAGE_DIR"], config = config)

        self.destination_folder_path = self.config['LOCALSTORE']['DESTINATION_FOLDER_PATH']
        csv_file_name = self.config[self.config["DESTINATION_TYPE"]]["CSV_FILE_NAME"]
        self.csv_file_name = self.ensure_csv_extension(csv_file_name)
        self.csv_file_path = self.destination_folder_path +"/"+ self.csv_file_name
        
        self.embedding_file = self.config[self.config["DESTINATION_TYPE"]]["EMBEDDING_FOLDER"]
        self.embedding_file_path = self.destination_folder_path + "/" + self.config[self.config["DESTINATION_TYPE"]]["EMBEDDING_FOLDER"]

        self.pdf_folder_name = self.config[self.config["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]
        self.landing_folder_path = self.destination_folder_path + "/" + self.pdf_folder_name
        self.doc_file_folder_path = self.destination_folder_path + "/" + self.config[self.config["DESTINATION_TYPE"]]["DOC_FOLDER_NAME"]
        self.processed_pdf_folder_name = self.config[self.config["DESTINATION_TYPE"]]["PROCESSED_PDF_FOLDER"]
        self.processed_pdf_folder_path = self.destination_folder_path + "/" + self.config[self.config["DESTINATION_TYPE"]]["PROCESSED_PDF_FOLDER"]

        self.master_pdf_section_name = self.config[self.config["DESTINATION_TYPE"]]["MASTER_PDF_SECTION_NAME"]
        self.master_pdf_section_path = self.destination_folder_path + "/" +  self.master_pdf_section_name
        self.create_folder_if_not_exists(self.landing_folder_path)
        self.create_folder_if_not_exists(self.doc_file_folder_path)
        self.create_folder_if_not_exists(self.processed_pdf_folder_path) 
        self.create_folder_if_not_exists(self.master_pdf_section_path)
       
                    
    def ensure_csv_extension(self,filename):
        if not filename.lower().endswith('.csv'):
            filename += '.csv'
        return filename
    
    def path_exists(self,path):
        return Path(path).exists()
    
    def read_csv(self):
        df = pd.read_csv(self.csv_file_path)
        df.fillna('NA', inplace=True)  # ✅ In-place, no copy
        return df
    
    def get_pdf_first_page(self, file_path):
        print("in first",file_path)
        try:
            doc = fitz.open(file_path)
            full_text = ""
            page = doc.load_page(0)
            text = page.get_text()
            full_text += text
        except Exception:
            print("An error occurred:")
        finally:
            doc.close()
        return full_text
    
    def get_pdf_text(self, file_path: str) -> str:
        try:
            doc = fitz.open(file_path)
            text_parts = []
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text = page.get_text()
                text_parts.append(text)
            return '\n'.join(text_parts) 
        except Exception:
            return ""
        finally:
            doc.close()
    
    def get_word_text(self,file_path: str) -> str:
        """
        Extract text from a .docx file and return it as a string.
        """
        try:
            doc = Document(file_path)
            full_text = []
            for para in doc.paragraphs:
                full_text.append(para.text)
            return "\n".join(full_text)
        except Exception as e:
            print("An error occurred while extracting text from the Word file:", e)
            return ""
    
    def save_csv(self, df,mode='w',header=True):
        df.to_csv(self.csv_file_path, mode=mode, header=header, index=False)
        
    def get_destination_folder_path(self):
        return self.destination_folder_path
    
    def get_destination_pdf_folder_path(self):
        return self.landing_folder_path
    
    def get_processed_pdf_folder_path(self):
        return self.processed_pdf_folder_path
    
    def save_pdf(self, response, pdf_save_location):
        with open(pdf_save_location, "wb") as pdf_file:
             pdf_file.write(response)

    def save_json(self, all_sections, file_location):
        with open(file_location, 'w') as json_file:
            json.dump(all_sections, json_file, indent=4)

########
    def list_files(self, folder_path):
            return [
                os.path.join(folder_path, filename)
                for filename in os.listdir(folder_path)
                if os.path.isfile(os.path.join(folder_path, filename)) and filename.lower().endswith(".pdf")
        ]

    def is_file_present(self, destination_folder, landing_pdf):
        return os.path.exists(os.path.join(destination_folder, os.path.basename(landing_pdf)))

    
    def get_csv_file_path(self):
        return self.csv_file_path
    
    def create_folder_if_not_exists(self,folder_path):
        path = Path(folder_path)
        path.mkdir(parents=True, exist_ok=True)
    
    def read_pdf_pages(self, file_path: str):
        if not os.path.exists(file_path):
            raise FileNotFoundError
        pages = self.pdf_processor.process_pdf(pdf_path=file_path)
        return pages

    def read_excel_pages(self, file_path, file_info):
        pages=[]
        df = pd.read_excel(file_path, sheet_name=file_info["sheet_name"], header=file_info["header_row_no"]) 
        rows_as_json = [json.dumps(row) for row in df.to_dict(orient='records')]
        for i, value in enumerate(rows_as_json):
            pages.append(Document(page_content=value,metadata={'page':i}))
        return pages
    
    def get_pdf_as_binary(self, pdf_path: str):
        with open(pdf_path, "rb") as file:
            pdf_content = file.read()
        return pdf_content
    
    def file_exist(self, file):
        return os.path.exists(self.destination_folder_path+"/"+file)

    def move_file_to_destination_folder(self, file_path):
            file_name = os.path.basename(file_path)
            new_path = os.path.join(self.processed_pdf_folder_path, file_name)
            try:
                shutil.copy(file_path, new_path)
                os.remove(file_path)
                print(f"File moved successfully from {file_path} to {new_path}")

            except Exception:
                print("An error occurred during the move operation: ")

    def get_files_to_be_processed(self):
        print("**1",self.landing_folder_path, flush=True)
        files_to_be_processed = []
        for root, dirs, files in os.walk(self.landing_folder_path):
            sorted_files = sorted(files, key=lambda f: os.path.getsize(os.path.join(root, f)))
            for file in sorted_files:

                if file.endswith(tuple(self.app_platform_config["SUPPORTED_FILE_EXTENSIONS"])):
                    files_to_be_processed.append(os.path.join(root, file))
        return files_to_be_processed
    
    def get_metadatas_to_be_processed(self, files_to_be_processed, metadatas=None):
        if metadatas is None:
            # Read CSV efficiently
            metadata_df = pd.read_csv(self.csv_file_path)
            metadata_df['id'] = metadata_df['id'].astype(str)
            metadata_df = metadata_df.fillna('NA')
            metadata_dict = {}
            for _, row in metadata_df.iterrows():
                row_dict = row.to_dict()
                metadata_dict[row_dict['id']] = row_dict
            
            del metadata_df  # Free memory
        else:
            metadata_dict = {m["id"]: m for m in metadatas}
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
        
        return files_matched, metas_to_be_processed
    
    def _ensure_datasets_loaded(self):
        """Load datasets only when needed"""
        if self._load_from_disk is None:
            from datasets import load_from_disk
            self._load_from_disk = load_from_disk
            
    def save_embeddings(self, dataset):
        self._ensure_datasets_loaded()
        dataset.save_to_disk(self.embedding_file_path)

    def get_embedding(self, file):
        self._ensure_datasets_loaded()
        dataset = self._load_from_disk(self.embedding_file_path)
        return dataset
    
    def get_page_count(self, file_path):
        doc = fitz.open(file_path)
        return doc.page_count
    
    def process_long_pdf_in_chunks(self, file_path, chunk_size=25, remainder_threshold=10):
        all_texts = []
        # Open the PDF document
        pdf_document = fitz.open(file_path)
        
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
            
        return all_texts
    
    def initialize_checkpoint_file(self, checkpoint_file):
        """Create the checkpoint file if it doesn't exist."""
        checkpoint_file_path = self.destination_folder_path + "/" + checkpoint_file
        if not os.path.exists(checkpoint_file_path):
            with open(checkpoint_file_path, 'w'):
                pass  # Create an empty file

    def is_doc_id_processed(self, doc_id, checkpoint_file):
        """Check if the doc_id is already processed."""
        checkpoint_file_path = self.destination_folder_path + "/" + checkpoint_file
        if not os.path.exists(checkpoint_file_path):
            return False

        with open(checkpoint_file_path, 'r') as f:
            processed_ids = f.read().splitlines()
            return doc_id in processed_ids
        
    def mark_doc_id_as_processed(self, doc_id, checkpoint_file):
        """Mark the doc_id as processed by adding it to the checkpoint file."""
        checkpoint_file_path = self.destination_folder_path + "/" + checkpoint_file
        with open(checkpoint_file_path, 'a') as f:
            f.write(f"{doc_id}\n")


