"""Various handler methods for code support."""
from __future__ import annotations

import importlib
import logging

import pandas as pd

logging.basicConfig(level=logging.INFO)




def generator_handler(config: dict) -> object:
    """Initialize and return a generator.

    Args:
    ----
        config (dict): Configuration parameters for initializing the generator.

    Returns:
    -------
        obj: An instance of the generator class.

    """
    try:
        generator_name = "Dz" + str(config["GENERATOR"]["MODEL_API"])
        full_import_path = \
            f"backend.app_platform.{config['PLATFORM'].lower()}.generator"
        generator_class = getattr\
            (importlib.import_module(full_import_path), generator_name)
        return generator_class(config)
    except Exception as e:
        logging.exception("Exception in generator_handler")
        handle_gracefully(e)
        return False

def embedding_handler(config: dict) -> object:
    """Initialize and return an embedding model.

    Args:
    ----
        config (dict): Configuration parameters for initializing the embedding model.

    Returns:
    -------
        obj: An instance of the embedding model class.

    """
    try:
        embedding_model_name = "Dz" + str(config["EMBEDDING"]["MODEL_API"])
        full_import_path = \
            f"backend.app_platform.{config['PLATFORM'].lower()}.embedding"
        embedding_class = getattr\
            (importlib.import_module(full_import_path), embedding_model_name)
        return embedding_class(config)
    except Exception as e:
        logging.exception("Exception in embedding_handler")
        handle_gracefully(e)

        return False

def vectordb_handler(config: dict, embedding: object) -> object:
    """Initialize and return a vector database handler.

    Args:
    ----
        config (dict): \
            Configuration parameters for initializing the vector database handler.
        embedding (obj): An instance of the embedding model class.

    Returns:
    -------
        obj: An instance of the vector database handler class.

    """
    try:
        vectordb_model_name = "Dz" + str(config["VECTOR"]["VECTOR_STORE_API"])
        full_import_path = \
            f"backend.app_platform.{config['PLATFORM'].lower()}.vectordb"

        vectordb_class = getattr\
            (importlib.import_module(full_import_path), vectordb_model_name)
        return vectordb_class(config, embedding)
    except Exception as e:
        logging.exception("Exception in vectordb_handler:")
        handle_gracefully(e)
        return False

def graphdb_handler(config: dict) -> object:
    """Initialize and return a graph database handler.

    Args:
    ----
        config (dict): \
            Configuration parameters for initializing the graph database handler.

    Returns:
    -------
        obj: An instance of the graph database handler class.

    """
    try:
        graphdb_model_name = \
            "Dz" + str(config["NEPTUNE_GRAPH"]["GRAPH_DATABASE_API"])
        full_import_path = \
            f"backend.app_platform.{config['PLATFORM'].lower()}.graphdb"

        graphdb_class = getattr\
            (importlib.import_module(full_import_path), graphdb_model_name)
        return graphdb_class(config=config)
    except Exception as e:
        logging.exception("Exception in graphdb_handler:")
        handle_gracefully(e)
        return False

def relationaldb_handler(text_database_name: str,rdbms_name: str,username: str,
                         password: str,
                         host: str,
                         port: int,
                         database_name: str) -> object:
    """Initialize and return a relational database handler.

    Args:
    ----
        text_database_name (str): The name of the database handler class.
        rdbms_name (str): The RDBMS name (e.g., 'mysql', 'postgresql').
        username (str): Username for connecting to the database.
        password (str): Password for connecting to the database.
        host (str): Hostname or IP address of the database server.
        port (int): Port number of the database server.
        database_name (str): Name of the database.

    Returns:
    -------
        obj: An instance of the relational database handler class.

    Raises:
    ------
        Exception: If an error occurs during initialization.

    """
    try:
        text_database_link  = \
            f"{rdbms_name}://{username}:{password}@{host}:{port}/{database_name}"

        full_import_path = "backend.core.database"
        textdb_class = \
            getattr(importlib.import_module(full_import_path), text_database_name)
        return textdb_class(text_database_link)
    except Exception as e:
        logging.exception("Exception in relationaldb_handler")
        handle_gracefully(e)
        return False

def command_handler(mode: str, **kwargs: dict) -> object:
    """Initialize and return a command handler.

    Args:
    ----
        mode (str): The mode of the command.
        **kwargs: Additional keyword arguments for initializing the command.

    Returns:
    -------
        obj: An instance of the command handler class.

    """
    mode = str(mode)
    full_import_path = f"backend.command.{mode.lower()}"
    command_class = getattr\
        (importlib.import_module(full_import_path),mode.capitalize())
    kwargs.get("generator")
    return command_class(**kwargs)

def metadata_handler(config: dict) -> pd.DataFrame:
    """Read metadata from a CSV file based on the provided configuration.

    Args:
    ----
        config (dict): Configuration parameters for reading metadata.

    Returns:
    -------
        pandas.DataFrame: A DataFrame containing the metadata.

    """
    try:
        regulator = config["REGULATOR"]
        file_name = regulator + "_GRAPH_METADATA_CSV_PATH"
        return pd.read_csv(config["DATA"][file_name])
    except Exception as e:
        logging.exception("Exception in metadata_handler")
        handle_gracefully(e)
        return False

def handle_gracefully(e: Exception) -> None:
    """Handle exceptions gracefully by logging them."""
    logging.exception("Exception in rbmbs_validator:%s",e)

def issue_tracker_handler(config: dict, **kwargs) -> object:
    """Initialize and return a command handler.

    Args:
    ----
        **kwargs: Additional keyword arguments for initializing the command.

    Returns:
    -------
        obj: An instance of the command handler class.

    """
    class_name = "DZ" + str(config['ISSUE_TRACKER']['NAME']).capitalize()
    full_import_path = f"backend.non_functional_block.issue_tracking.{config['ISSUE_TRACKER']['NAME'].lower()}"
    command_class = getattr\
        (importlib.import_module(full_import_path),class_name)
    return command_class(cfg=config, **kwargs)

