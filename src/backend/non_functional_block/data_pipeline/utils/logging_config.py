
from loguru import logger
import os
import getpass
import logging
import sys
# Get current system username
username = getpass.getuser()

# Define log directory
log_dir = "logs/complieaze_data_pipeline"
os.makedirs(log_dir, exist_ok=True)

logger.remove()  # Remove default handler

# Define a log format with timestamp
log_format = "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"

logger.add(
    os.path.join(log_dir, f"centralized_{username}.log"),
    level="INFO",
    rotation="1 week",
    retention="1 month",
    format=log_format
)

# Phase-specific logs with username in the file name
phases = ["data_scrapping", "data_ingestion", "data_completeness_validation","saas_fulfillment_apis","saas_temporal_worker","saas_manager","saas_webhook_server", "application","marketplace","marketplace_billing", "database_ingestion_automation", "text_db_ingestion", "azure_search_migration"]
for phase in phases:
    logger.add(
        os.path.join(log_dir, f"{phase}_{username}.log"),
        filter=lambda record, p=phase: record["extra"].get("phase") == p,
        level="INFO",
        format=log_format,
        rotation="1 week",
        retention="1 month"
    )

def setup_standard_logging():
    """Configure standard Python logging for Temporal workers"""
    
    # Remove all existing handlers
    logging.getLogger().handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        fmt='[%(asctime)s] %(levelname)-8s %(name)s: %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(console_handler)
    
    # Prevent propagation issues
    root_logger.propagate = False
    
    return root_logger
