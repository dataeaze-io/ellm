import argparse
import os
import sys
from pathlib import Path

# Try to import custom logger first, fallback to standard logging
try:
    from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
    # Bind the phase once for this module
    logger = logger.bind(phase="database_ingestion_automation")
    print("✅ Using custom logger from project")
except ImportError as e:
    print(f"⚠️  Custom logger not found ({e}), using standard logging")
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('database_ingestion_automation.log')
        ]
    )
    logger = logging.getLogger(__name__)

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Azure Search Migration Script',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --config config.toml --secrets secrets.toml
  %(prog)s -c /path/to/config.toml -s /path/to/secrets.toml
  %(prog)s --config config.toml  # Uses default secrets file
        """
    )
    
    parser.add_argument(
        '-c', '--config',
        required=True,
        type=str,
        help='Path to the main configuration TOML file'
    )
    
    parser.add_argument(
        '-s', '--secrets',
        default='.secrets.toml',
        type=str,
        help='Path to the secrets configuration TOML file (default: .secrets.toml)'
    )
    
    parser.add_argument(
        '--batch-size',
        type=int,
        default=5000,
        help='Batch size for processing (default: 5000)'
    )
    
    parser.add_argument(
        '--regulator-workers',
        type=int,
        default=3,
        help='Number of parallel regulator workers (default: 3)'
    )
    
    parser.add_argument(
        '--streaming-workers',
        type=int,
        default=12,
        help='Number of streaming workers per regulator (default: 12)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='Azure Search Migration Script v1.0'
    )
    
    return parser.parse_args()


def validate_config_files(config_file: str, secret_config_file: str):
    """Validate that configuration files exist and are readable"""
    config_path = Path(config_file)
    secret_path = Path(secret_config_file)
    
    if not config_path.exists():
        logger.error(f"Configuration file does not exist: {config_file}")
        sys.exit(1)
    
    if not config_path.is_file():
        logger.error(f"Configuration path is not a file: {config_file}")
        sys.exit(1)
    
    if not os.access(config_path, os.R_OK):
        logger.error(f"Configuration file is not readable: {config_file}")
        sys.exit(1)
    
    if not secret_path.exists():
        logger.error(f"Secrets file does not exist: {secret_config_file}")
        sys.exit(1)
    
    if not secret_path.is_file():
        logger.error(f"Secrets path is not a file: {secret_config_file}")
        sys.exit(1)
    
    if not os.access(secret_path, os.R_OK):
        logger.error(f"Secrets file is not readable: {secret_config_file}")
        sys.exit(1)
    
    logger.info(f"✅ Configuration files validated successfully")
    logger.info(f"   Config file: {config_path.absolute()}")
    logger.info(f"   Secrets file: {secret_path.absolute()}")
