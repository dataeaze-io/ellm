"""Validate the configuration parameters and test connections to various services."""
from __future__ import annotations

import logging
from pathlib import Path
from sqlmodel import Session, create_engine, text

from src.backend.core.handler import (
    embedding_handler,
    generator_handler,
    graphdb_handler,
    handle_gracefully,
    vectordb_handler,
)

# Configure logging
logging.basicConfig(level=logging.INFO)

def validation(config: dict) -> bool:
    """Validate the configuration parameters and test connections to various services.

    Args:
    ----
        config (dict): Configuration parameters.

    Returns:
    -------
        bool: True if all validations pass and\
        connections are successful, False otherwise.

    """
    try:

        data_path = validate_data_paths(config)
        rdbms_user = rdbms_validator(config=config, rdbms_type="USER")
        # rdbms_textdb = rdbms_validator(config=config, rdbms_type="TEXTDB")
        # generator = generator_handler(config=config).test_connection()
        generator_statuses = {
            "COMPARE_DOCUMENT": generator_handler(config=config, usecase="COMPARE_DOCUMENT").test_connection(),
            "CHECKLIST_CREATION": generator_handler(config=config, usecase="CHECKLIST_CREATION").test_connection(),
            "REFERENCES_CHANGES": generator_handler(config=config, usecase="REFERENCES_CHANGES").test_connection(),
            "QUESTION_ANSWERING": generator_handler(config=config, usecase="QUESTION_ANSWERING").test_connection()
        }
        for usecase, status in generator_statuses.items():
                    if status:
                        logging.info(f"✅ Connection to {config['PLATFORM']} generator for '{usecase}' succeeded.")
                    else:
                        logging.warning(f"❌ Connection to {config['PLATFORM']} generator for '{usecase}' failed.")

        generator_all = all(generator_statuses.values())
        if data_path:
            logging.info("All paths validation successful.")
        else:
            logging.info("Some paths validation failed.")

        to_validate = [data_path,rdbms_user,generator_all]

        if not config["DISABLE_VECTOR_DB"]:
            embedder = embedding_handler(config=config).test_connection()
            if embedder:
                logging.info\
                    ("Connection to %s embedding model successful .",config["PLATFORM"])
            else:
                logging.info("Connection to %s embedding model failed .",config["PLATFORM"])
            to_validate.append(embedder)

            vector = vectordb_handler(config=config,\
                embedding=embedding_handler(config=config)).test_connection()

            if vector:
                logging.info\
                    ("Connection to %s vector database successful .",config["PLATFORM"])
            else:
                logging.info("Connection to %s vector database failed .",config["PLATFORM"])

            to_validate.append(vector)

        if not config["DISABLE_GRAPH_DB"]:
            graph = graphdb_handler(config=config).test_connection()
            if graph:
                logging.info\
                    ("Connection to %s graph database successful .",config["PLATFORM"])
            else:
                logging.info("Connection to %s graph database failed .",config["PLATFORM"])
            to_validate.append(graph)

        return all(to_validate)


    except Exception as e:
        logging.exception("Exception in Validation:")
        handle_gracefully(e)
        return False

def validate_data_paths(config: dict) -> bool:
    """Validate the data paths specified in the configuration.

    Args:
    ----
        config (dict): Configuration parameters.

    Returns:
    -------
        bool: True if all data paths are valid, False otherwise.

    """
    try:
        def is_valid_path(path: str) -> bool:
            """Check if the path exists."""
            return Path(path).exists()

        # Track if any validation fails
        validation_status = True

        if config.get("PLATFORM") == "ON_PREMISE1":
            index_path = config.get("VECTOR", {}).get("INDEX_PATH") + "/index.faiss"
            pkl_path = config.get("VECTOR", {}).get("INDEX_PATH") + "/index.faiss"
            path_to_check = {"vector_index_path": \
                index_path, "vector_pickle_path": pkl_path}
            for value in path_to_check.values():
                if not isinstance(value, str) \
                    or not is_valid_path(value):
                    logging.info\
                        ("Error in vector section: %s is not a valid path.", value)
                    validation_status = False

        # Check paths in config section
        if "DATA" in config:
            config_section = config["DATA"]
            for value in config_section.values():
                if not isinstance(value, str) or not is_valid_path(value):
                    logging.info\
                        ("Error in DATA section: %s is not a valid path.", value)
                    validation_status = False

    except Exception as e:
        logging.exception("Exception in Validation of data_paths")
        handle_gracefully(e)
        return False

    return validation_status




def rdbms_validator(config: dict, rdbms_type: str) -> bool:
    """Test the connection to the relational database specified in the configuration.

    Args:
    ----
        config (dict): Configuration parameters.
        rdbms_type (str): The type of relational database to test.

    Returns:
    -------
        bool: True if the connection is successful, False otherwise.

    """
    try:
        # Define the database connection parameters
        # str(config["RDBMS"][rdbms_type]["RDBMS_NAME"])
        username = str(config["RDBMS"][rdbms_type]["USERNAME"])
        password = str(config["RDBMS_PASSWORD"][f"{rdbms_type}_PASSWORD"])
        host = str(config["RDBMS"][rdbms_type]["HOST"])
        database_name = str(config["RDBMS"][rdbms_type]["DATABASE_NAME"])
        port = int(config["RDBMS"][rdbms_type]["PORT"])
        rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"])
        
        database_link = f"{rdbms_name}://{username}:{password}@{host}:{port}/{database_name}"
        engine = create_engine(database_link)
        with Session(engine) as session:
            session.execute(text("SELECT version();"))
    except Exception as e:
        logging.info("Connection to %s - rdbms  failed.",rdbms_type)
        logging.exception("Exception in rbmbs_validator")
        handle_gracefully(e)
        return False

    else:
        logging.info("Connection to %s - rdbms successful.",rdbms_type)
        return True