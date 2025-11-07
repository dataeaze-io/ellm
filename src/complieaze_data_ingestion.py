#!/usr/bin/env python3
"""
ELLM Data Pipeline CLI Entry Point
"""

import sys
import os
import signal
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
from src.backend.utils.garbage_collector import AdaptiveGC, format_gc_stats, get_rss_bytes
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
        description="ELLM Data Pipeline CLI - Enterprise Legal Language Model Data Processing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default adaptive GC (2GB target, 4% time budget)
  %(prog)s -c config.toml -t pull_and_ingest
  
  # Run with custom memory limit for 32GB VM
  %(prog)s -c config.toml -t pull_and_ingest --gc-target-rss-mb 2048
  
  # Quick 2-minute verification test
  %(prog)s -c config.toml -t pull_data --gc-target-rss-mb 1024 \\
      --gc-time-budget-pct 5.0 --gc-check-interval 2.0
  
  # Custom threshold bounds for tight memory constraints
  %(prog)s -c config.toml -t pull_and_ingest --gc-target-rss-mb 1024 \\
      --gc-min-threshold 100,5,5 --gc-max-threshold 50000,500,500
  
  # Disable adaptive GC (use Python defaults)
  %(prog)s -c config.toml -t pull_data --disable-adaptive-gc
  
  # Process specific databases
  %(prog)s -c config.toml -t ingest_dump_data -d vector text
        """
    )
    
    # Core pipeline arguments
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
        help="Databases to ingest (for ingest_dump_data task)"
    )
    
    parser.add_argument(
        "--doc-type",
        type=str,
        nargs="+",
        choices=["circulars", "master_circulars", "master_directions"],
        required=False,
        help="Document types to process (for update_textdb task)"
    )
    
    # Adaptive GC configuration arguments
    gc_group = parser.add_argument_group('Adaptive GC Options')
    gc_group.add_argument(
        "--gc-target-rss-mb",
        type=int,
        default=2048,
        help="Target RSS memory in MB (default: 2048 for 32GB VM)"
    )
    gc_group.add_argument(
        "--gc-time-budget-pct",
        type=float,
        default=4.0,
        help="GC time budget as percentage of wall-clock time (default: 4.0)"
    )
    gc_group.add_argument(
        "--gc-check-interval",
        type=float,
        default=5.0,
        help="GC adjustment check interval in seconds (default: 5.0)"
    )
    gc_group.add_argument(
        "--gc-window-seconds",
        type=int,
        default=120,
        help="GC time calculation window in seconds (default: 120)"
    )
    
    gc_group.add_argument(
        "--gc-min-threshold",
        type=str,
        default="200,10,10",
        help="Minimum GC thresholds as 'gen0,gen1,gen2' (default: 200,10,10)"
    )
    
    gc_group.add_argument(
        "--gc-max-threshold",
        type=str,
        default="100000,1000,1000",
        help="Maximum GC thresholds as 'gen0,gen1,gen2' (default: 100000,1000,1000)"
    )
    
    gc_group.add_argument(
        "--disable-adaptive-gc",
        action="store_true",
        help="Disable adaptive GC and use Python defaults"
    )
    
    # Advanced GC tuning (hidden from main help)
    gc_group.add_argument("--gc-k-mem", type=float, default=1.2, help=argparse.SUPPRESS)
    gc_group.add_argument("--gc-k-time", type=float, default=0.8, help=argparse.SUPPRESS)
    gc_group.add_argument("--gc-smoothing", type=float, default=0.5, help=argparse.SUPPRESS)
    gc_group.add_argument("--gc-change-cap", type=float, default=25.0, help=argparse.SUPPRESS)

    parser.add_argument(
        "--mode",
        type=str,
        choices=["incremental", "full"],
        default="full",
        help="Ingestion mode: 'incremental' for single-threaded processing, 'full' for parallel processing (default: full)"
    )

    return parser.parse_args()

def parse_threshold_string(threshold_str):
    """
    Parse threshold string into tuple of three integers.
    
    Args:
        threshold_str: String in format "gen0,gen1,gen2" (e.g., "200,10,10")
    
    Returns:
        tuple: Three integers (gen0, gen1, gen2)
    
    Raises:
        ValueError: If string format is invalid
    """
    try:
        parts = threshold_str.split(',')
        if len(parts) != 3:
            raise ValueError(f"Threshold must have exactly 3 values, got {len(parts)}")
        
        values = tuple(int(x.strip()) for x in parts)
        
        # Validate all values are positive
        if any(v <= 0 for v in values):
            raise ValueError("All threshold values must be positive")
        
        return values
    
    except ValueError as e:
        logging.error(f"Invalid threshold format '{threshold_str}': {e}")
        logging.error("Expected format: 'gen0,gen1,gen2' (e.g., '200,10,10')")
        sys.exit(1)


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

def validate_gc_thresholds(min_threshold, max_threshold):
    """
    Validate that min thresholds are less than max thresholds.
    
    Args:
        min_threshold: Tuple of (gen0, gen1, gen2) minimum values
        max_threshold: Tuple of (gen0, gen1, gen2) maximum values
    
    Raises:
        SystemExit: If validation fails
    """
    for i, (min_val, max_val) in enumerate(zip(min_threshold, max_threshold)):
        if min_val >= max_val:
            gen_name = ['gen0', 'gen1', 'gen2'][i]
            logging.error(
                f"Invalid GC thresholds for {gen_name}: "
                f"min ({min_val}) must be less than max ({max_val})"
            )
            sys.exit(1)



def execute_task(args, data_ingest, data_dump, doc_type=None, link=None):
    """
    Execute the specified pipeline task.
    
    Args:
        args: Parsed command-line arguments
        data_ingest: DataIngestion instance
        data_dump: DataDumpIngest instance
        doc_type: Document type (optional)
        link: Document link (optional)
    """
    if args.task == "pull_data":
        if doc_type and link:
            data_ingest.pull_data(doc_type=doc_type, link=link)
        else:
            logging.warning("pull_data requires doc_type and link")
    
    elif args.task == "ingest_pull_data":
        data_ingest.ingest_pull_data()
    
    elif args.task == "pull_and_ingest":
        if doc_type and link:
            data_ingest.pull_data(doc_type=doc_type, link=link)
            data_ingest.ingest_pull_data()
        else:
            logging.warning("pull_and_ingest requires doc_type and link")
    
    elif args.task == "validate_completeness":
        data_ingest.validate_completeness()
    
    elif args.task == "ingest_dump_data":
        if args.databases:
            for db_type in args.databases:
                logging.info(f"Processing database: {db_type}")
                if db_type == "vector":
                    data_dump.create_index_vectordb()
                elif db_type == "text":
                    data_dump.restore_postgresql()
                elif db_type == "graph":
                    data_dump.update_neo4j_from_csv()
        else:
            logging.info("Processing all databases...")
            data_dump.update_neo4j_from_csv()
            data_dump.restore_postgresql()
            data_dump.create_index_vectordb()
    
    elif args.task == "update_textdb":
        if args.doc_type:
            data_ingest.update_existing(doc_type=args.doc_type)
        else:
            logging.error("Please specify document type using --doc-type")
            sys.exit(1)


def log_gc_stats_periodically(gc_controller, interval=10):
    """
    Helper to log GC stats at intervals during processing.
    
    Args:
        gc_controller: AdaptiveGC instance
        interval: Number of iterations between logs (default: 10)
    """
    if gc_controller:
        stats = gc_controller.get_stats()
        logging.info(f"[GC Stats] {format_gc_stats(stats)}")


def main():
    """Main entry point for the data pipeline CLI."""
    # Display version information
    print(get_version(), flush=True)
    
    # Parse command line arguments
    args = parse_args()
    
    # Validate config file
    validate_config_file(args.config_file)
    
    # Parse and validate GC thresholds
    min_threshold = parse_threshold_string(args.gc_min_threshold)
    max_threshold = parse_threshold_string(args.gc_max_threshold)
    validate_gc_thresholds(min_threshold, max_threshold)
    
    # Initialize adaptive GC controller
    gc_controller = None
    if not args.disable_adaptive_gc:
        logging.info("="*70)
        logging.info("Initializing Adaptive Garbage Collection for ELLM Pipeline")
        logging.info("="*70)
        
        gc_controller = AdaptiveGC(
            target_rss_mb=args.gc_target_rss_mb,
            time_budget_pct=args.gc_time_budget_pct,
            check_interval_s=args.gc_check_interval,
            window_seconds=args.gc_window_seconds,
            min_threshold=min_threshold,
            max_threshold=max_threshold,
            change_cap_pct=args.gc_change_cap,
            k_mem=args.gc_k_mem,
            k_time=args.gc_k_time,
            smoothing=args.gc_smoothing,
        )
        gc_controller.start()
        logging.info("Adaptive GC enabled and running")
        logging.info("="*70)
    else:
        logging.info("Adaptive GC disabled - using Python default GC settings")
    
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
        
        if not circular_dict and args.task in ["pull_data", "pull_and_ingest"]:
            logging.error("REGULATOR_DOC_TYPE configuration is required for this task")
            sys.exit(1)
        
        logging.info("="*70)
        logging.info(f"Starting task: {args.task}")
        logging.info(f"Regulator: {regulator}")
        if circular_dict:
            logging.info(f"Documents to process: {len(circular_dict)}")
        logging.info("="*70)
        
        # Process based on task type
        if args.task in ["pull_data", "pull_and_ingest"]:
            # Tasks that require iterating through document types
            for idx, (doc_type, link) in enumerate(
                tqdm(circular_dict.items(), 
                     desc=f"Processing {regulator} documents",
                     unit="doc")
            ):
                # Log GC stats periodically (every 10 documents)
                if gc_controller and idx > 0 and idx % 10 == 0:
                    log_gc_stats_periodically(gc_controller)
                
                # Execute the task
                execute_task(args, data_ingest, data_dump, doc_type, link)
        
        else:
            # Tasks that don't require document iteration
            execute_task(args, data_ingest, data_dump)
        
        logging.info("="*70)
        logging.info("Data pipeline task completed successfully!")
        logging.info("="*70)
        
        # Final GC statistics
        if gc_controller:
            final_stats = gc_controller.get_stats()
            logging.info("="*70)
            logging.info("Final Garbage Collection Statistics:")
            logging.info(f"  Target RSS: {final_stats['target_rss_mb']} MB")
            logging.info(f"  Current RSS: {final_stats['rss_mb']:.1f} MB")
            logging.info(f"  Memory Status: {'✓ Within target' if final_stats['rss_mb'] <= final_stats['target_rss_mb'] else '⚠ Above target'}")
            logging.info(f"  GC Time: {final_stats['gc_time_pct']:.2f}% (budget: {final_stats['time_budget_pct']:.2f}%)")
            logging.info(f"  GC Status: {'✓ Within budget' if final_stats['gc_time_pct'] <= final_stats['time_budget_pct'] else '⚠ Above budget'}")
            logging.info(f"  Total Adjustments: {final_stats['adjustment_count']}")
            logging.info(f"  GC Collections: {final_stats['gc_event_count']}")
            logging.info(f"  Final Thresholds: {final_stats['current_thresholds']}")
            logging.info("="*70)
    
    except KeyboardInterrupt:
        logging.info("\nOperation cancelled by user")
        sys.exit(signal.SIGINT)
    
    except FileNotFoundError as e:
        logging.error(f"Configuration file not found: {e}")
        sys.exit(1)
    
    except KeyError as e:
        logging.error(f"Missing required configuration key: {e}")
        sys.exit(1)
    
    except Exception as main_error:
        logging.error(f"Failed to run the data pipeline: {main_error}", exc_info=True)
        sys.exit(1)
    
    finally:
        # Clean shutdown
        logging.info("Shutting down pipeline...")
        
        # Stop GC controller
        if gc_controller:
            gc_controller.stop()
        
        logging.info("ELLM Data Pipeline execution completed")


if __name__ == "__main__":
    main()