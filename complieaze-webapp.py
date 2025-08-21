from src.backend.domain.complieaze import DzComplieaze
import multiprocessing
import gunicorn.app.base
import argparse
import pkgutil
import re
from pathlib import Path
import os
base_dir = str(Path.home())

def number_of_workers():
    return (multiprocessing.cpu_count() * 2) + 1

class StandaloneApplication(gunicorn.app.base.BaseApplication):

    def __init__(self, app, options=None):
        self.options = options or {}
        self.application = app
        super().__init__()

    def load_config(self):
        config = {key: value for key, value in self.options.items()
                  if key in self.cfg.settings and value is not None}
        for key, value in config.items():
            self.cfg.set(key.lower(), value)

    def load(self):
        return self.application


if __name__ == '__main__':
    
    header_b = pkgutil.get_data('version','version.txt' )
    header_utf = header_b.decode('UTF-8', 'ignore')
    print(header_utf,flush=True)
    config_file = os.path.join(base_dir, "config/on_premise_config.toml")
    secret_config_file = os.path.join(base_dir, "config/.secrets.toml")
    secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)


    app = DzComplieaze(__name__,
                    static_folder="frontend/build",
                    static_url_path="/",
                    config_file=config_file,
                    secret_config_file=secret_config_file)
    flask_app = app.get_application()
    
    parser = argparse.ArgumentParser(prog="complieaze-app", 
                                     description="complieaze Gen AI assistant for regulatory compliances by dataeaze systems")
    
    parser.add_argument('-i', '--host', required=True, type=str, default='0.0.0.0', help="hostname (default: 5000)")
    parser.add_argument('-p', '--port', required=True, type=int, default=5000, help="port (default: 5000)")
    parser.add_argument('-w', '--workers', required=True, type=int, default=number_of_workers(), help = "no of gunicorn workers threads (default:number of cores * 2 + 1)")
    parser.add_argument('-t', '--timeout', required=True, type=int, default=180, help="timeout (default: 180)")
    args = parser.parse_args()
    options = {
        'bind': '%s:%s' % (args.host, args.port),
        'workers': args.workers,
        'timeout': args.timeout
    }
    StandaloneApplication(flask_app, options).run()