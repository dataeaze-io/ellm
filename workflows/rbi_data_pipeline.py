import os
from pathlib import Path
import json
from tqdm import tqdm
from backend.non_functional_block.data_pipeline.regulators.rbi.datascraper import (
    RbiDataScraper,
)
from backend.non_functional_block.data_pipeline.regulators.rbi.dataloader import (
    RbiDataLoader,
)
from backend.non_functional_block.data_pipeline.notifications.notification_manager import (
    NotificationManager,
)
from backend.non_functional_block.data_pipeline.regulators.rbi.dataprocessor import (
    RecursivePDFProcessor,
)
from backend.non_functional_block.data_pipeline.regulators.rbi import utils
from backend.core.database import CompliDataBase
from backend.core.handler import (
    graphdb_handler,
    generator_handler,
    embedding_handler,
    vectordb_handler,
)

from dynaconf import Dynaconf

# from vertexai.preview.generative_models import GenerativeModel, GenerationConfig
# import vertexai
# os.environ['OPENAI_API_KEY'] = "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"
# PROJECT_ID = 'tonytom'
# LOCATION = 'us-central1'
# vertexai.init(project=PROJECT_ID, location=LOCATION)
# model = GenerativeModel("gemini-1.0-pro-001")
# generation_config = GenerationConfig(
#     temperature=0,
#     max_output_tokens=8192,
# )
config_file = "backend/config/aws_config.toml"
secret_config_file = "backend/config/.secrets.toml"
cfg = Dynaconf(settings_files=[config_file, secret_config_file])

# landing_folder_path = "/home/ubuntu/complieaze/bankereaze/backend/non_functional_block/data_pipeline/landing"
landing_folder_path = "/home/ubuntu/rbi_pdfs_2024"
destination_folder_path = "/home/ubuntu/bankereaze_data/rbi_pdfs"  # "/home/ubuntu/complieaze/bankereaze/backend/non_functional_block/data_pipeline/data"
front_end_folder_path = (
    "/home/ubuntu/complieaze/bankereaze/frontend/public/Circular_Files"
)
text_db = CompliDataBase(
    database_link="postgresql://postgres:pass@localhost:5432/rbi_text_db_complete_tony"
)
scraper = RbiDataScraper()
graph_db = graphdb_handler(config=cfg)
generator = generator_handler(config=cfg)
embedding_model = embedding_handler(config=cfg)
vector_db = vectordb_handler(config=cfg, embedding=embedding_model)
# llm = ChatOpenAI(temperature=0.01, model_name='gpt-4-turbo-preview')
processor = RecursivePDFProcessor(chunk_size=500, chunk_overlap=50)
data_loader = RbiDataLoader(
    landing_folder=landing_folder_path,
    destination_folder=destination_folder_path,
    text_db=text_db,
    graph_db=graph_db,
    processor=processor,
    vector_db=vector_db,
    generator=generator,
)

sender_email = "complieaze.alerts@dataeaze.io"
password = "Complieaze@123"
notif_instance = NotificationManager(
    sender_email=sender_email, password=password, text_db=text_db, graph_db=graph_db
)


def rbi_data_pipeline():
    # metadatas = scraper.fetch_latest_circulars(file_path = "/home/ubuntu/rbi_march_docs.html")
    home_path = Path.home()
    meta_2024_path = home_path / "circulars_2024.json"
    text = meta_2024_path.read_text()
    metadatas = json.loads(text)
    # pdf_links = [i["pdf_link"] for i in metadatas]
    # ids = [i["id"] for i in metadatas]
    # save_paths = [os.path.join(landing_folder_path, j + ".pdf") for j in ids]
    # print("Metdatas", metadatas)
    # print(ids, "METADATA IDS")
    # Download pdfs to landing path
    # download_pdfs = [
    #     scraper.download_pdf(url=i, pdf_save_location=j)
    #     for i, j in tqdm(zip(pdf_links, save_paths), total=len(pdf_links))
    # ]  # noqa: F841

    # Scan landing to filter the files that are to be ingested
    print("Scanning the landing folder......")
    files_to_be_processed = data_loader.scan_landing_destination()
    # print(files_to_be_processed)
    print("Started ingestion in textdb.....")

    file_names = [os.path.basename(path) for path in files_to_be_processed]
    # print(file_names)
    ids_to_be_processed = [os.path.splitext(i)[0] for i in file_names]
    print(ids_to_be_processed)
    # metadatas_to_be_processed = [i for i in metadatas if i['id'] in ids_to_be_processed]
    metadatas_to_be_processed = []
    for id in ids_to_be_processed:
        for meta in metadatas:
            if meta["id"] == id:
                metadatas_to_be_processed.append(meta)
    # print("METADAT IDS", [i['id'] for i in metadatas_to_be_processed])
    # print(metadatas_to_be_processed, "METADATAS")
    # print(len(metadatas_to_be_processed))
    # print(len(files_to_be_processed))
    # print(metadatas_to_be_processed[4])
    # print(files_to_be_processed[4])
    # Ingest the files into text database
    for file, metadata in tqdm(
        zip(files_to_be_processed, metadatas_to_be_processed),
        total=len(files_to_be_processed),
    ):
        # print(metadata)
        data_loader.ingest_file_text_db(
            file_path=file, metadata=metadata, file_type="pdf"
        )
        data_loader.ingest_file_graph_db(
            file_path=file, file_type="pdf", metadata=metadata
        )
        data_loader.ingest_action_table(file_path=file, metadata=metadata)
        data_loader.move_to_data_folder(
            file_path=file, data_folder=destination_folder_path
        )

    print("Done ingestion in text_db")
    # notif_instance.create_notification(metadatas=metadatas_to_be_processed)
    print("Pipeline executed successfully")


if __name__ == "__main__":
    rbi_data_pipeline()
    # query = """
    # As you are aware, the Master Direction - Classification, Valuation and Operation of Investment Portfolio of Commercial Banks (Directions),
    # 2023 dated September 12, 2023 (hereinafter referred as ‘MD on Investment’) inter alia provides a clearly identifiable trading book under
    # ‘Held for Trading (HFT)’ accounting sub-classification and introduces AFS-reserve which would be part of regulatory capital.
    # In view of the changes cited above, it has been decided to amend the capital adequacy guidelines in alignment with the MD on Investment.
    # """
    # response = vector_db.query_similarity_search_with_score(query)
    # print(response)
