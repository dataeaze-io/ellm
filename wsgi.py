from backend.domain.complieaze import DzComplieaze


## Select an appropriate config

# config_file = "backend/config/settings.toml"
# config_file = "backend/config/on_premise_config.toml"
config_file = "backend/config/aws_config.toml"
# config_file = "complieaze/bankereaze/backend/config/on_premise_config.toml"

secret_config_file = "backend/config/.secrets.toml"

# print(__name__)

app = DzComplieaze(__name__,
                   static_folder="frontend/build",
                   static_url_path="/",
                   config_file=config_file,
                   secret_config_file=secret_config_file)


flask_app = app.get_application()


# if __name__ == "__main__":
#     flask_app.run_app()
    # pass