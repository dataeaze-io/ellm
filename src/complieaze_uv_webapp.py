#!/usr/bin/env python3
"""
ELLM Web Application Entry Point
"""

import sys
import os
from pathlib import Path
import multiprocessing
import gunicorn.app.base
import argparse
import pkgutil
import re

# Add the current directory to Python path to handle imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Import the main application class
try:
    from src.backend.domain.complieaze import DzComplieaze
except ImportError as e:
    print(f"Error importing DzComplieaze: {e}")
    print("Please ensure the backend module is properly installed.")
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
    print(get_version(), flush=True)
    
    # Configuration files
    config_file = "/home/vaishnavi/Dataeaze/doc_comparator/config/azure_config.toml"
    secret_config_file = "/home/vaishnavi/Dataeaze/doc_comparator/config/.secrets.toml"
    
    # Sanitize the secret config file path
    secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)
    
    # Determine frontend build path
    HERE = Path(__file__).parent.parent  # Go up to project root
    FRONTEND_BUILD = HERE / "frontend" / "build"
    
    print(f"Frontend build path: {FRONTEND_BUILD}", flush=True)
    if not FRONTEND_BUILD.exists():
        print(f"Error: Frontend build directory {FRONTEND_BUILD} does not exist.", flush=True)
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
    
    # Parse arguments
    args = parser.parse_args()
    
    # Create the Flask application
    try:
        app = create_app()
    except Exception as e:
        print(f"Failed to create application: {e}")
        sys.exit(1)
    
    # Configure Gunicorn options
    if args.debug:
        print("Running in debug mode...")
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
        
        print(f"Starting ELLM server on {args.host}:{args.port}")
        print(f"Workers: {args.workers}, Timeout: {args.timeout}s")
        
        # Start the Gunicorn server
        StandaloneApplication(app, options).run()


if __name__ == '__main__':
    main()