#!/usr/bin/env python3
"""
ELLM Web Application Entry Point with Temporal worker
"""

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
import daemon.pidfile
from daemon import DaemonContext
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from pathlib import Path
# Add the current directory to Python path to handle imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

base_dir = str(Path.home())

# Import the main application class
try:
    from src.backend.domain.complieaze import DzComplieaze
except ImportError as e:
    logger.bind(phase="application").info(f"Error importing DzComplieaze: {e}")
    logger.bind(phase="application").info("Please ensure the backend module is properly installed.")
    sys.exit(1)


def number_of_workers():
    """Calculate optimal number of workers based on CPU cores."""
    return (multiprocessing.cpu_count() * 2) + 1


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
    
    # Configuration files
    config_file = os.path.join(base_dir, "config/on_premise_config.toml")
    secret_config_file = os.path.join(base_dir, "config/.secrets.toml")
    
    # Sanitize the secret config file path
    secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)
    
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


def setup_signal_handlers():
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        logger.bind(phase="application").info(f"\nReceived signal {signum}. Shutting down...")
        stop_temporal_worker_daemon()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def main():
    """Main entry point for the application."""
    # Setup signal handlers for graceful shutdown
    setup_signal_handlers()
    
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
        stop_temporal_worker_daemon()
        sys.exit(1)
    
    # Configure and start the application
    try:
        if args.debug:
            logger.bind(phase="application").info("Running in debug mode...")
            app.run(host=args.host, port=args.port, debug=True)
        else:
            options = {
                'bind': f'{args.host}:{args.port}',
                'workers': args.workers,
                'timeout': args.timeout,
                'worker_class': 'sync',
                'max_requests': 1000,
                'max_requests_jitter': 100,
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
        # Cleanup: stop temporal worker daemon
        stop_temporal_worker_daemon()


if __name__ == '__main__':
    main()