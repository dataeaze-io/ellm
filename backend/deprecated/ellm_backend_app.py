from dynaconf import Dynaconf
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
import os


class ELLMBackendApp(Flask):
    def __init__(self):
       
        self.cfg = Dynaconf(envvar_prefix="ELLM",
                            settings_files=['config/settings.toml', 'config/.secrets.toml']
                            )
        self.app = Flask(__name__,
                         static_folder=os.path.join(self.cfg.PROJECT_FOLDER_PATH,
                                                    "frontend/build"),
                         static_url_path="/",
                         )
        self.app.wsgi_app = ProxyFix(self.app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

        # self.llm: DzLLM = None

        super().__init__(__name__)


    def run(self, prompt: str):

        response = self.llm(prompt)
        return "Bot: " + response

        self.run()


if __name__ == '__main__':
    app = ELLMBackendApp()
    app.run()