"""Various handler methods for code support."""
from __future__ import annotations

import importlib

import pandas as pd


def generator_handler(config: dict)-> object:
    """Initialize and return a generator.

    Args:
    ----
        config (dict): Configuration parameters for initializing the generator.

    Returns:
    -------
        obj: An instance of the generator class.

    """
    generator_name = "Dz" +  str(config["GENERATOR"]["MODEL_API"])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.generator"
    generator_class = getattr(importlib.import_module(full_import_path), generator_name)
    return generator_class(config)

def embedding_handler(config: dict)-> object:
    """Initialize and return an embedding model.

    Args:
    ----
        config (dict): Configuration parameters for \
            initializing the embedding model.

    Returns:
    -------
        obj: An instance of the embedding model class.

    """
    embedding_model_name = "Dz" +  str(config["EMBEDDING"]["MODEL_API"])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.embedding"
    embedding_class = \
        getattr(importlib.import_module(full_import_path), embedding_model_name)
    return embedding_class(config)

def vectordb_handler(config: dict,embedding: object) -> object:
    """Initialize and return a vector database handler.

    Args:
    ----
        config (dict): Configuration parameters for \
            initializing the vector database handler.
        embedding (obj): An instance of the embedding model class.

    Returns:
    -------
        obj: An instance of the vector database handler class.

    """
    vectordb_model_name = "Dz" +  str(config["VECTOR"]["VECTOR_STORE_API"])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.vectordb"
    vectordb_class = \
        getattr(importlib.import_module(full_import_path), vectordb_model_name)
    return vectordb_class(config,embedding)

def graphdb_handler(config: dict) -> object:
    """Initialize and return a graph database handler.

    Args:
    ----
        config (dict): Configuration parameters for\
            initializing the graph database handler.

    Returns:
    -------
        obj: An instance of the graph database handler class.

    """
    graphdb_model_name = "Dz" +  str(config["GRAPH"]["GRAPH_DATABASE_API"])
    full_import_path = f"backend.app_platform.{config['PLATFORM'].lower()}.graphdb"
    graphdb_class = \
        getattr(importlib.import_module(full_import_path), graphdb_model_name)
    return graphdb_class(config=config)

def relationaldb_handler(config: dict) -> object:
    """Initialize and return a relational database handler.

    Args:
    ----
        config (dict): Configuration parameters for \
            initializing the relational database handler.

    Returns:
    -------
        obj: An instance of the relational database handler class.

    """
    text_database_name = str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"])
    rdbms_name = str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"])
    username = str(config["RDBMS"]["TEXTDB"]["USERNAME"])
    password = str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"])
    host = str(config["RDBMS"]["TEXTDB"]["HOST"])
    port = int(config["RDBMS"]["TEXTDB"]["PORT"])
    database_name = str(config["RDBMS"]["TEXTDB"]["DATABASE_NAME"])
    text_database_link  = \
        f"{rdbms_name}://{username}:{password}@{host}:{port}/{database_name}"

    full_import_path = "backend.core.database"
    textdb_class = \
        getattr(importlib.import_module(full_import_path), text_database_name)
    return textdb_class(text_database_link)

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
    command_class = getattr(importlib.import_module(full_import_path),mode.capitalize())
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
    regulator = config["REGULATOR"]
    file_name = regulator + "_GRAPH_METADATA_CSV_PATH"
    return pd.read_csv(config["DATA"][file_name])



