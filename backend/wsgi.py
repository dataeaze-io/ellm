# from app_copy import app
# from ellm_backend_app import ELLMBackendApp
from application.application import DZApplication
from application.complieaze_app import DZComplieazeApp

def get_application(app_handler: DZApplication):
    return app_handler.app

# config_file = "config/settings.toml"
config_file = "config/on_premise_config.toml"
secret_config_file = "config/.secrets.toml"

app = get_application(DZComplieazeApp(env_prefix="Complieaze",settings=config_file,secret=secret_config_file))
if __name__ == "__main__": 
    app.run()

