
from backend.domain.complieaze import DzComplieaze
import re
from backend.temporal_workflows.temporal_utils import TemporalUtils  # Import the utility class


config_file = "/home/azureuser/config/on_premise_config.toml"

secret_config_file = "/home/azureuser/config/.secrets.toml"
secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)

# print(__name__)

app = DzComplieaze(__name__,
                   static_folder="frontend/build",
                   static_url_path="/",
                   config_file=config_file,
                   secret_config_file=secret_config_file)

# Initialize the Temporal utilities
temporal_host = "localhost:7233"

temporal_utils = TemporalUtils(
    temporal_host=temporal_host,
    max_workers=10
)

# Make it available to your application
app.temporal_utils = temporal_utils

flask_app = app.get_application()

# if __name__ == "__main__":
#     flask_app.run(host='0.0.0.0',port=5000)