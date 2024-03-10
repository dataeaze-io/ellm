from backend.domain.complieaze import DzComplieaze
import os

# config_file = "backend/config/settings.toml"
# config_file = "backend/config/on_premise_config.toml"
config_file = "backend/config/aws_config.toml"
# config_file = "complieaze/bankereaze/backend/config/on_premise_config.toml"

# secret_config_file ='backend/config/.secrets.toml'
secret_config_file = "backend/config/.secrets.toml"
# secret_config_file = '/home/user/Dataeaze/DataSci/Enterprise_llm/.secrets.toml'




app = DzComplieaze(__name__,
                   config_file=config_file,
                   secret_config_file=secret_config_file)

if __name__ == "__main__":
    app.run_app()