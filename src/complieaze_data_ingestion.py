#!/usr/bin/env python3
"""
ELLM Data Pipeline CLI Entry Point
"""

import sys
import os
from pathlib import Path
import argparse
import toml
import logging
import pkgutil
from tqdm import tqdm
from dynaconf import Dynaconf
import ray
from src.backend.non_functional_block.data_pipeline.core.data_ingestion import DataIngestion
from src.backend.non_functional_block.data_pipeline.core.data_dump_ingest import DataDumpIngest
from src.backend.functional_blocks.rate_limiter import RateLimiterFactory
# Add the current directory to Python path to handle imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))


# Configure logging
logging.basicConfig(level=logging.INFO)


def get_version():
    """Get version information from version.txt."""
    try:
        header_b = pkgutil.get_data('version', 'version.txt')
        if header_b:
            return header_b.decode('UTF-8', 'ignore')
        else:
            return "ELLM v0.1.0"
    except Exception:
        return "ELLM v0.1.0"


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        prog="ellm-pipeline",
        description="ELLM Data Pipeline CLI - Enterprise Legal Language Model Data Processing"
    )
    
    parser.add_argument(
        "-c", "--config_file", 
        type=str, 
        required=True, 
        help="Path to the config file"
    )
    
    parser.add_argument(
        "-t", "--task", 
        type=str, 
        choices=[
            "pull_data", 
            "ingest_pull_data", 
            "pull_and_ingest", 
            "ingest_dump_data", 
            "update_textdb", 
            "validate_completeness"
        ], 
        required=True, 
        help="Task to perform"
    )
    
    parser.add_argument(
        "-d", "--databases", 
        type=str, 
        nargs="+", 
        choices=["text", "vector", "graph"], 
        required=False, 
        help="Database to ingest"
    )
    
    parser.add_argument(
        "--doc-type",
        type=str,
        nargs="+",
        choices=["circulars", "master_circulars", "master_directions"],
        required=False,
        help="Document type to ingest"
    )

    parser.add_argument(
        "--mode",
        type=str,
        choices=["incremental", "full"],
        default="full",
        help="Ingestion mode: 'incremental' for single-threaded processing, 'full' for parallel processing (default: full)"
    )

    return parser.parse_args()


def validate_config_file(config_file_path):
    """Validate that the config file exists and is readable."""
    config_path = Path(config_file_path)
    if not config_path.exists():
        print(f"Error: Config file '{config_file_path}' does not exist.")
        sys.exit(1)
    
    if not config_path.is_file():
        print(f"Error: Config file '{config_file_path}' is not a file.")
        sys.exit(1)
    
    try:
        with open(config_path, 'r') as f:
            toml.load(f)
    except Exception as e:
        print(f"Error: Unable to parse config file '{config_file_path}': {e}")
        sys.exit(1)


def main():
    """Main entry point for the data pipeline CLI."""
    # Display version information
    print(get_version(), flush=True)
    
    # Parse command line arguments
    args = parse_args()
    
    # Validate config file
    validate_config_file(args.config_file)
    
    try:
        # Load configuration
        config = toml.load(args.config_file)
        
        azure_config = Dynaconf(settings_files=[config["DATA_INGESTION"]["CONFIG_FILE"], config["DATA_INGESTION"]["SECRET_CONFIG_FILE"]])

        # Configure Ray and rate limiter based on mode
        if args.mode == "incremental":
            # Incremental mode: single-threaded, local rate limiter
            num_cpus = azure_config['RAY']['INCREMENTAL_NUM_CPUS']            
            use_ray_limiter = False
            print(f"Running in INCREMENTAL mode: num_cpus={num_cpus}, use_ray={use_ray_limiter}")
        else:
            # Full mode: parallel processing, Ray-based rate limiter
            # Calculate num_cpus based on available cores
            total_cpus = os.cpu_count() or 1
            # Use config value if available, otherwise use 80% of available cores (recommended for CPU-intensive tasks)
            num_cpus = azure_config.get('RAY', {}).get('FULL_NUM_CPUS', max(1, int(total_cpus * 0.8)))
            use_ray_limiter = True
            print(f"Running in FULL mode: num_cpus={num_cpus} (total available: {total_cpus}), use_ray={use_ray_limiter}")

        # Initialize Ray with calculated num_cpus
        ray.init(ignore_reinit_error=True, num_cpus=num_cpus)

        # Create rate limiter based on mode
        rate_limiter = RateLimiterFactory.create_rate_limiter(
            rpm=azure_config['RATE_LIMITER']['RATE_LIMITS'],
            use_ray=use_ray_limiter
        )
        
        # Initialize data pipeline components
        data_ingest = DataIngestion(config_data_ingestion=config, rate_limiter=rate_limiter)
        data_dump = DataDumpIngest(config=config)
        
        # Get document types and regulator info from config
        circular_dict = config.get('REGULATOR_DOC_TYPE', {})
        regulator = config.get("REGULATOR", "Unknown")
        
        if not circular_dict:
            print("Warning: No REGULATOR_DOC_TYPE found in config")
        
        # Process based on task type
        if args.task in ["pull_data", "pull_and_ingest"]:
            # Tasks that require iterating through document types
            if not circular_dict:
                print("Error: REGULATOR_DOC_TYPE configuration is required for this task")
                sys.exit(1)
            
            for doc_type, link in tqdm(circular_dict.items(), desc="Processing documents", unit=regulator):
                if args.task == "pull_data":
                    data_ingest.pull_data(doc_type=doc_type, link=link)
                elif args.task == "pull_and_ingest":
                    data_ingest.pull_data(doc_type=doc_type, link=link)
                    data_ingest.ingest_pull_data()
        
        elif args.task == "ingest_pull_data":
            data_ingest.ingest_pull_data()
        
        elif args.task == 'validate_completeness':
            data_ingest.validate_completeness()
        
        elif args.task == "ingest_dump_data":
            if args.databases:
                for entry in args.databases:
                    print(f"Processing database: {entry}")
                    if entry == "vector":
                        data_dump.create_index_vectordb()
                    elif entry == "text":
                        data_dump.restore_postgresql()
                    elif entry == "graph":
                        data_dump.update_neo4j_from_csv()
            else:
                print("Processing all databases...")
                data_dump.update_neo4j_from_csv()
                data_dump.restore_postgresql()
                data_dump.create_index_vectordb()
        
        elif args.task == "update_textdb":
            if args.doc_type:
                data_ingest.update_existing(doc_type=args.doc_type)
            else:
                print("Error: Please specify the document type to update using --doc-type")
                sys.exit(1)
        
        print("Data pipeline task completed successfully!")
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as main_error:
        logging.error(f"Failed to run the data pipeline: {main_error}")
        sys.exit(1)


if __name__ == "__main__":
    main()