from backend.domain.sqleaze import DZSQLEaze

## Select an appropriate config

# config_file = "backend/config/settings.toml"
# config_file = "backend/config/on_premise_config.toml"
config_file = "backend/config/on_premise_config.toml"
# config_file = "complieaze/bankereaze/backend/config/on_premise_config.toml"

secret_config_file = "backend/config/.secrets.toml"

# print(__name__)

app = DZSQLEaze(__name__,
                static_folder="frontend/build",
                static_url_path="/",
                config_file=config_file,
                secret_config_file=secret_config_file)

flask_app = app.get_application()

print(flask_app)
flask_app.run(host="0.0.0.0", port=5000, debug=False)

# if __name__ == "__main__":
#     flask_app.run_app()
#     pass
