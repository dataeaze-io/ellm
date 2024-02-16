# from app_copy import app
# from ellm_backend_app import ELLMBackendApp
from application.application import DZApplication
from application.complieaze_app import DZComplieazeApp

# app = ELLMBackendApp()
def get_application(app_handler: DZApplication):
    return app_handler.app
app = get_application(DZComplieazeApp(env_prefix="Complieaze",settings="/home/user/LLM/complieaze_3/bankereaze/backend/config/settings.toml",secret="/home/user/LLM/complieaze_3/bankereaze/backend/config/.secrets.toml"))
if __name__ == "__main__": 
    app.run()

