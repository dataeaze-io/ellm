
from loguru import logger
import os
import getpass
import platform
hostname = platform.node()


# Get current system username
username = getpass.getuser()

# Define log directory
log_dir = "logs/complieaze_data_pipeline"
os.makedirs(log_dir, exist_ok=True)

logger.remove()  # Remove default handler

# Define a log format with timestamp
log_format = "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"

logger.add(
    os.path.join(log_dir, f"centralized_{hostname}_{username}.log"),
    level="INFO",
    rotation="1 week",
    retention="1 month",
    format=log_format
)

# Phase-specific logs with username in the file name
phases = ["data_scrapping", "data_ingestion", "data_completeness_validation"]
for phase in phases:
    logger.add(
        os.path.join(log_dir, f"{phase}_{hostname}_{username}.log"),
        filter=lambda record, p=phase: record["extra"].get("phase") == p,
        level="INFO",
        format=log_format,
        rotation="1 week",
        retention="1 month"
    )
