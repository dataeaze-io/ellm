import sys
from pathlib import Path
from database_service.database_service_utils import DataIngestionDatabase
from document_service.docling_section_extractor import DoclingSectionExtractor
from document_service.document_ingestor_utils import DocumentIngestorService
from logger_service.core import Logger
from workflow_service.workflow_utils import WorkflowService

if len(sys.argv) != 4:
    print("Usage: python workflow.py <documents_directory> <logs_directory> <database_url>")
    sys.exit(1)

landing_folder_path = Path(sys.argv[1])
log_dir = sys.argv[2]
database_url = sys.argv[3]
loggers = {i:Logger(name = i, log_dir = log_dir).get_logger() for i in ["document_ingestion", "section_extraction"]}
database = DataIngestionDatabase(database_url=database_url)
document_ingestor = DocumentIngestorService(database=database, logger=loggers["document_ingestion"])
section_extractor = DoclingSectionExtractor(database=database, logger=loggers["section_extraction"])
workflow_service = WorkflowService(database=database, document_ingestor=document_ingestor, section_extractor=section_extractor, loggers=loggers)

landing_folder_path = Path(sys.argv[1])
files = [i for i in landing_folder_path.iterdir()]
documents = workflow_service.execute(files)