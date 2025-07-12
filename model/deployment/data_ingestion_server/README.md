# Data Ingestion Server

## Usage

### Create a virtual environment

```bash
uv venv data_ingest_env --python 3.10
source  data_ingest_env/bin/activate
```

### Install the dependencies

```bash
uv pip install -r requirements.txt
```

### Run the workflow

```bash
python workflow.py <documents_directory> <log_directory> <database_url>
```

where:

1. <documents_directory> is the directory which contains the documents that you want to ingest
2. <log_directory> is the path of the directory where the logs will be saved
3. <database_url> is the connection string of the format `dialect+driver://username:password@host:port/database` where

    - dialect: The type of database (e.g., postgresql, mysql, sqlite, oracle)
    - driver: The database driver to use (optional)
    - username: The database user
    - password: The database user's password
    - host: The host where the database server is running
    - port: The port the database server is listening on
    - database: The name of the database

### Run using a local sqlite database

If you don't have any databases installed you can run the workflow using sqlite

```bash
python workflow.py landing_folder logs sqlite:///dataingest.db
```

To run the above command you are expected to have the documents to be ingested saved in a directory named landing_folder
