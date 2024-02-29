from complieaze_app import DZComplieazeApp


# config_file = "backend/config/settings.toml"
config_file = "backend/config/on_premise_config.toml"
# config_file = "backend/config/azure_config.toml"


secret_config_file = '/home/user/Dataeaze/DataSci/Enterprise_llm/.secrets.toml'
# secret_config_file = "backend/config/.secrets.toml"


app = DZComplieazeApp(__name__, config_file=config_file, secret_config_file=secret_config_file, static_folder="frontend/build",static_url_path="/")
    
if __name__ == "__main__": 
    app.run_app()



