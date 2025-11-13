#!/usr/bin/env python3
"""
ELLM Web Application Entry Point with Temporal worker
"""

from gevent import monkey
monkey.patch_all()

import sys
from pathlib import Path
import multiprocessing
import gunicorn.app.base
import argparse
import pkgutil
import re
import subprocess
import signal
import time
import threading
import daemon
import os
import toml
import daemon.pidfile
from daemon import DaemonContext
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.utils.garbage_collector import AdaptiveGC, format_gc_stats, get_rss_bytes
# Add the current directory to Python path to handle imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

base_dir = str(Path.home())

# Configuration files
config_file = os.path.join(base_dir, "config/azure_config.toml")
secret_config_file = os.path.join(base_dir, "config/.secrets.toml")

# Sanitize the secret config file path
secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)

config = toml.load(config_file)
gunicorn_cfg = config.get("GUNICORN", {})
total_memory_mb = int(gunicorn_cfg.get("TOTAL_MEMORY_MB", 10240))
memory_per_worker_mb = int(gunicorn_cfg.get("MEMORY_PER_WORKER_MB", 320))

# Import the main application class
try:
    from src.backend.domain.complieaze import DzComplieaze
except ImportError as e:
    logger.bind(phase="application").info(f"Error importing DzComplieaze: {e}")
    logger.bind(phase="application").info("Please ensure the backend module is properly installed.")
    sys.exit(1)


# def number_of_workers():
#     """Calculate optimal number of workers based on CPU cores."""
#     return (multiprocessing.cpu_count() * 2) + 1

def number_of_workers():
    """Calculate optimal number of workers based on [GUNICORN] config."""
    cores = multiprocessing.cpu_count()
    return min((cores * 2) + 1, total_memory_mb // memory_per_worker_mb)



class StandaloneApplication(gunicorn.app.base.BaseApplication):
    """Standalone Gunicorn application wrapper."""

    def __init__(self, app, options=None):
        self.options = options or {}
        self.application = app
        super().__init__()

    def load_config(self):
        """Load configuration for Gunicorn."""
        config = {
            key: value for key, value in self.options.items()
            if key in self.cfg.settings and value is not None
        }
        for key, value in config.items():
            self.cfg.set(key.lower(), value)

    def load(self):
        """Load the Flask application."""
        return self.application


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


def create_app():
    """Create and configure the Flask application."""
    logger.bind(phase="application").info(get_version())
    
    
    # Determine frontend build path
    HERE = Path(__file__).parent.parent  # Go up to project root
    FRONTEND_BUILD = HERE / "frontend" / "build"
    
    logger.bind(phase="application").info(f"Frontend build path: {FRONTEND_BUILD}")
    if not FRONTEND_BUILD.exists():
        logger.bind(phase="application").error(f"Error: Frontend build directory {FRONTEND_BUILD} does not exist.")
        sys.exit(1)
    
    # Create the application instance
    dz = DzComplieaze(
        __name__,
        static_folder=str(FRONTEND_BUILD),
        static_url_path="/",
        config_file=config_file,
        secret_config_file=secret_config_file,
    )
    
    return dz.get_application()


def start_temporal_worker_daemon():
    """Start the temporal worker as a daemon process."""
    try:
        # Define paths
        worker_script = current_dir / "src" / "backend" / "temporal_workflows" / "worker.py"
        pid_file = "/tmp/temporal_worker.pid"
        log_file = "/tmp/temporal_worker.log"
        
        # Ensure the worker script exists
        if not worker_script.exists():
            logger.bind(phase="application").info(f"Warning: Temporal worker script not found at {worker_script}")
            return False
        
        # Define the daemon task
        def run_temporal_worker():
            """Run the temporal worker process."""
            try:
                # Change to the temporal workflows directory
                os.chdir(worker_script.parent)
                
                # Execute the worker script
                result = subprocess.run([
                    sys.executable, "worker.py"
                ], capture_output=True, text=True)
                
                # Log any output
                with open(log_file, 'a') as f:
                    f.write(f"Worker started at {time.time()}\n")
                    if result.stdout:
                        f.write(f"STDOUT: {result.stdout}\n")
                    if result.stderr:
                        f.write(f"STDERR: {result.stderr}\n")
                        
            except Exception as e:
                with open(log_file, 'a') as f:
                    f.write(f"Error running temporal worker: {e}\n")
        
        # Create daemon context
        daemon_context = DaemonContext(
            pidfile=daemon.pidfile.TimeoutPIDLockFile(pid_file),
            working_directory=str(current_dir),
            umask=0o002,
        )
        
        # Start the daemon
        logger.bind(phase="application").info("Starting Temporal worker daemon...")
        
        def start_daemon():
            with daemon_context:
                run_temporal_worker()
        
        # Start daemon in a separate thread to avoid blocking
        daemon_thread = threading.Thread(target=start_daemon, daemon=True)
        daemon_thread.start()
        
        # Give the daemon a moment to start
        time.sleep(2)
        
        # Check if daemon started successfully
        if os.path.exists(pid_file):
            logger.bind(phase="application").info(f"Temporal worker daemon started successfully. PID file: {pid_file}")
            return True
        else:
            logger.bind(phase="application").info("Failed to start temporal worker daemon")
            return False
            
    except Exception as e:
        logger.bind(phase="application").error(f"Error starting temporal worker daemon: {e}")
        return False


def stop_temporal_worker_daemon():
    """Stop the temporal worker daemon."""
    pid_file = "/tmp/temporal_worker.pid"
    try:
        if os.path.exists(pid_file):
            with open(pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            # Try to terminate the process
            os.kill(pid, signal.SIGTERM)
            time.sleep(2)
            
            # If still running, force kill
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # Process already terminated
            
            # Remove PID file
            os.remove(pid_file)
            logger.bind(phase="application").info("Temporal worker daemon stopped")
            
    except Exception as e:
        logger.bind(phase="application").error(f"Error stopping temporal worker daemon: {e}")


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
        logger.bind(phase="application").error(f"Invalid threshold format '{threshold_str}': {e}")
        logger.bind(phase="application").error("Expected format: 'gen0,gen1,gen2' (e.g., '200,10,10')")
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
            logger.bind(phase="application").error(
                f"Invalid GC thresholds for {gen_name}: "
                f"min ({min_val}) must be less than max ({max_val})"
            )
            sys.exit(1)


def load_gc_config():
    """
    Load GC configuration from config file.

    Returns:
        dict: GC configuration dictionary with defaults if not found
    """
    try:
        return config.get('ADAPTIVE_GC', {})
    except Exception as e:
        logger.bind(phase="application").warning(f"Failed to load GC config from {config_file}: {e}")
        return {}


def setup_signal_handlers(gc_controller=None):
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        logger.bind(phase="application").info(f"\nReceived signal {signum}. Shutting down...")
        if gc_controller:
            gc_controller.stop()
        stop_temporal_worker_daemon()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def main():
    """Main entry point for the application."""
    # Create argument parser
    parser = argparse.ArgumentParser(
        prog="ellm",
        description="ELLM - Enterprise Legal Language Model for Compliance by Dataeaze Systems"
    )
    
    parser.add_argument(
        '-i', '--host', 
        type=str, 
        default='0.0.0.0',
        help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        '-p', '--port', 
        type=int, 
        default=5000,
        help="Port to bind to (default: 5000)"
    )
    parser.add_argument(
        '-w', '--workers', 
        type=int, 
        default=number_of_workers(),
        help=f"Number of worker processes (default: {number_of_workers()})"
    )
    parser.add_argument(
        '-t', '--timeout', 
        type=int, 
        default=60000,
        help="Worker timeout in seconds (default: 60000)"
    )
    parser.add_argument(
        '--debug', 
        action='store_true',
        help="Run in debug mode (single worker, no timeout)"
    )
    parser.add_argument(
        '--no-temporal', 
        action='store_true',
        help="Skip starting the temporal worker daemon"
    )
    
    # Parse arguments
    args = parser.parse_args()

    # Load GC configuration from config file
    gc_config = load_gc_config()

    # Get GC settings from config with defaults
    gc_enabled = gc_config.get('ENABLED', True)
    gc_target_rss_mb = gc_config.get('TARGET_RSS_MB', 2048)
    gc_time_budget_pct = gc_config.get('TIME_BUDGET_PCT', 4.0)
    gc_check_interval = gc_config.get('CHECK_INTERVAL', 5.0)
    gc_window_seconds = gc_config.get('WINDOW_SECONDS', 120)
    gc_min_threshold_str = gc_config.get('MIN_THRESHOLD', "200,10,10")
    gc_max_threshold_str = gc_config.get('MAX_THRESHOLD', "100000,1000,1000")
    gc_k_mem = gc_config.get('K_MEM', 1.2)
    gc_k_time = gc_config.get('K_TIME', 0.8)
    gc_smoothing = gc_config.get('SMOOTHING', 0.5)
    gc_change_cap = gc_config.get('CHANGE_CAP', 25.0)

    # Parse and validate GC thresholds
    min_threshold = parse_threshold_string(gc_min_threshold_str)
    max_threshold = parse_threshold_string(gc_max_threshold_str)
    validate_gc_thresholds(min_threshold, max_threshold)

    # Initialize adaptive GC controller
    gc_controller = None
    if gc_enabled:
        logger.bind(phase="application").info("="*70)
        logger.bind(phase="application").info("Initializing Adaptive Garbage Collection for ELLM Web Application")
        logger.bind(phase="application").info("="*70)

        gc_controller = AdaptiveGC(
            target_rss_mb=gc_target_rss_mb,
            time_budget_pct=gc_time_budget_pct,
            check_interval_s=gc_check_interval,
            window_seconds=gc_window_seconds,
            min_threshold=min_threshold,
            max_threshold=max_threshold,
            change_cap_pct=gc_change_cap,
            k_mem=gc_k_mem,
            k_time=gc_k_time,
            smoothing=gc_smoothing,
        )
        gc_controller.start()
        logger.bind(phase="application").info("Adaptive GC enabled and running")
        logger.bind(phase="application").info("="*70)
    else:
        logger.bind(phase="application").info("Adaptive GC disabled - using Python default GC settings")

    # Setup signal handlers for graceful shutdown
    setup_signal_handlers(gc_controller)

    # Start temporal worker daemon (unless disabled)
    if not args.no_temporal:
        success = start_temporal_worker_daemon()
        if not success:
            logger.bind(phase="application").info("Warning: Failed to start temporal worker daemon. Continuing without it...")
    
    # Create the Flask application
    try:
        app = create_app()
    except Exception as e:
        logger.bind(phase="application").error(f"Failed to create application: {e}")
        if gc_controller:
            gc_controller.stop()
        stop_temporal_worker_daemon()
        sys.exit(1)
    
    # Configure and start the application
    try:
        
        options = {
            'bind': f'{args.host}:{args.port}',
            'workers': args.workers,
            'timeout': args.timeout,
            'worker_class': 'gevent',
            'max_requests': 100,
            'max_requests_jitter': 10,
            'max_memory_per_worker': memory_per_worker_mb,  # MB
            'worker_connections' : 1000,
            'graceful_timeout' : 30,
            'preload_app': True,
            'keepalive': 2,
        }
        
        logger.bind(phase="application").info(f"Starting ELLM server on {args.host}:{args.port}")
        logger.bind(phase="application").info(f"Workers: {args.workers}, Timeout: {args.timeout}s")
        
        # Start the Gunicorn server
        StandaloneApplication(app, options).run()
            
    except KeyboardInterrupt:
        logger.bind(phase="application").info("\nShutting down...")
    except Exception as e:
        logger.bind(phase="application").error(f"Application error: {e}")
    finally:
        # Final GC statistics
        if gc_controller:
            final_stats = gc_controller.get_stats()
            logger.bind(phase="application").info("="*70)
            logger.bind(phase="application").info("Final Garbage Collection Statistics:")
            logger.bind(phase="application").info(f"  Target RSS: {final_stats['target_rss_mb']} MB")
            logger.bind(phase="application").info(f"  Current RSS: {final_stats['rss_mb']:.1f} MB")
            logger.bind(phase="application").info(f"  Memory Status: {'✓ Within target' if final_stats['rss_mb'] <= final_stats['target_rss_mb'] else '⚠ Above target'}")
            logger.bind(phase="application").info(f"  GC Time: {final_stats['gc_time_pct']:.2f}% (budget: {final_stats['time_budget_pct']:.2f}%)")
            logger.bind(phase="application").info(f"  GC Status: {'✓ Within budget' if final_stats['gc_time_pct'] <= final_stats['time_budget_pct'] else '⚠ Above budget'}")
            logger.bind(phase="application").info(f"  Total Adjustments: {final_stats['adjustment_count']}")
            logger.bind(phase="application").info(f"  GC Collections: {final_stats['gc_event_count']}")
            logger.bind(phase="application").info(f"  Final Thresholds: {final_stats['current_thresholds']}")
            logger.bind(phase="application").info("="*70)

        # Cleanup: stop GC controller and temporal worker daemon
        if gc_controller:
            gc_controller.stop()
        stop_temporal_worker_daemon()


if __name__ == '__main__':
    main()