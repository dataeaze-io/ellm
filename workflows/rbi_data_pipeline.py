import os
from tqdm import tqdm
import pandas as pd
from backend.non_functional_block.data_pipeline.regulators.rbi.datascraper import RbiDataScraper
from backend.non_functional_block.data_pipeline.regulators.rbi.dataloader import RbiDataLoader
from backend.non_functional_block.data_pipeline.notifications.notification_manager import NotificationManager
from backend.non_functional_block.data_pipeline.regulators.rbi.dataprocessor import RecursivePDFProcessor
from backend.non_functional_block.data_pipeline.regulators.rbi import utils
from backend.core.database import CompliDataBase
from backend.core.handler import graphdb_handler
from langchain.chat_models import ChatOpenAI

from dynaconf import Dynaconf
from vertexai.preview.generative_models import GenerativeModel, GenerationConfig
import vertexai
os.environ['OPENAI_API_KEY'] = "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"
PROJECT_ID = 'tonytom'
LOCATION = 'us-central1'
vertexai.init(project=PROJECT_ID, location=LOCATION)
model = GenerativeModel("gemini-1.0-pro-001")
generation_config = GenerationConfig(
    temperature=0,
    max_output_tokens=8192,
)
config_file = "backend/config/aws_config.toml"
secret_config_file = "backend/config/.secrets.toml"
cfg = Dynaconf(settings_files=[config_file, secret_config_file])

landing_folder_path = "/home/ubuntu/complieaze/bankereaze/backend/non_functional_block/data_pipeline/landing"
destination_folder_path = "/home/ubuntu/complieaze/bankereaze/backend/non_functional_block/data_pipeline/data" #"/home/ubuntu/complieaze/bankereaze/backend/non_functional_block/data_pipeline/data" 
front_end_folder_path = "/home/ubuntu/complieaze/bankereaze/frontend/public/Circular_Files"
text_db = CompliDataBase(database_link="postgresql://postgres:pass@localhost:5432/rbi_text_db")
scraper = RbiDataScraper()
graph_db = graphdb_handler(config=cfg)
kgraph_prompt = utils.get_kgraph_prompt()
action_prompt = utils.get_action_prompt()
llm = ChatOpenAI(temperature=0.01, model_name='gpt-4-turbo-preview')
processor = RecursivePDFProcessor(chunk_size=500, chunk_overlap=50)
data_loader = RbiDataLoader(
    landing_folder=landing_folder_path,
    destination_folder=destination_folder_path,
    text_db=text_db,
    graph_db=graph_db,
    processor=processor,
    llm=llm,
    model=model,
    generation_config=generation_config,
    kgraph_prompt=kgraph_prompt,
    action_prompt=action_prompt
)

sender_email = "nayan.gpt@dataeaze.io"
password = "Pass@123"
notif_instance = NotificationManager(
    sender_email=sender_email,
    password=password,
    data_path=landing_folder_path,
    text_db=text_db,
    graph_db=graph_db
)

def rbi_data_pipeline():
    metadatas = scraper.fetch_latest_circulars()
    pdf_links = [i['pdf_link'] for i in metadatas]
    ids = [i['id'] for i in metadatas]
    save_paths = [os.path.join(landing_folder_path, j + ".pdf") for j in ids]

    # Download pdfs to landing path
    download_pdfs = [scraper.download_pdf(url=i, pdf_save_location=j) for i, j in tqdm(zip(pdf_links, save_paths), total=len(pdf_links))]

    # Scan landing to filter the files that are to be ingested
    files_to_be_processed = data_loader.scan_landing_destination()
    print(files_to_be_processed)
    print("Started ingestion in textdb")

    file_names = [os.path.basename(path) for path in files_to_be_processed]
    ids_to_be_processed = [os.path.splitext(i)[0] for i in file_names]
    metadatas_to_be_processed = [i for i in metadatas if i['id'] in ids_to_be_processed]
    print(metadatas_to_be_processed, "METADATAS")
    # Ingest the files into text database
    for file, metadata in tqdm(zip(files_to_be_processed, metadatas_to_be_processed), total=len(files_to_be_processed)):
        print(metadata)
        data_loader.ingest_file_text_db(
            file_path=file,
            metadata=metadata,
            file_type="pdf"
        )
        # data_loader.ingest_file_graph_db(file_path=file, file_type="pdf", metadata=metadata)
        data_loader.ingest_action_table(file_path=file, metadata=metadata)
        data_loader.move_to_data_folder(file_path=file, data_folder = destination_folder_path)
        data_loader.move_to_data_folder(file_path=file, data_folder = front_end_folder_path)
    print("Done ingestion in text_db")
    notif_instance.create_notification(metadatas_to_be_processed)
    print("Pipeline executed successfully")

if __name__ == "__main__":
    rbi_data_pipeline()