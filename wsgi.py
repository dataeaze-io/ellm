
# from backend.domain.complieaze import DzComplieaze
from backend.domain.sqleaze import DZSQLEaze

import re

# config_file = "config/azure_config.toml"
config_file = "/home/user/Desktop/dataeaze/updated_ellm/ellm/backend/config/on_premise_config.toml"

secret_config_file = "config/.secrets.toml"
secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)

# print(__name__)

# app = DzComplieaze(__name__,
#                    static_folder="frontend/build",
#                    static_url_path="/",
#                    config_file=config_file,
#                    secret_config_file=secret_config_file)

app = DZSQLEaze(__name__,
                   static_folder="frontend/build",
                   static_url_path="/",
                   config_file=config_file,
                   secret_config_file=secret_config_file)


flask_app = app.get_application()

if __name__ == "__main__":
    flask_app.run(host='0.0.0.0',port=5000)
