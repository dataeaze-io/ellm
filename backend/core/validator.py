"""Validate the configuration parameters and test connections to various services."""
from __future__ import annotations

# from pathlib import Path
import os

from backend.core.handler import (
    embedding_handler,
    generator_handler,
    graphdb_handler,
    vectordb_handler,
)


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
    data_path = validate_data_paths(config)
    # rdbms = relationaldb_handler(config=config).test_connection()
    generator = generator_handler(config=config).test_connection()
    embedder = embedding_handler(config=config).test_connection()
    vector = vectordb_handler(config=config,embedding=\
        embedding_handler(config=config)).test_connection()
    graph = graphdb_handler(config=config).test_connection()

    # Check if any connection test failed
    return all([data_path, generator, embedder, vector, graph])

def validate_data_paths(config: dict) -> bool:
    """Validate the data paths specified in the configuration.

    Args:
    ----
        config (dict): Configuration parameters.

    Returns:
    -------
        bool: True if all data paths are valid, False otherwise.

    """

    def is_valid_path(path: str) -> bool:
        # Check if the path exists
        return os.path.exists(path)

    # Track if any validation fails
    validation_failed = False

    if config["PLATFORM"] == "ON_PREMISE":
        index_path = config["VECTOR"]["INDEX_PATH"] + "/index.faiss"
        pkl_path = config["VECTOR"]["INDEX_PATH"] + "/index.faiss"
        path_to_check = {"vector_index_path": index_path,"vector_pickle_path": pkl_path}
        for value in path_to_check.values():
            if not isinstance(value, str) and is_valid_path(value):
                validation_failed = True

    # Check paths in config section
    if "DATA" in config:
        config_section = config["DATA"]
        for value in config_section.values():
            if isinstance(value, str) and is_valid_path(value):
                pass
            else:
                validation_failed = True

    # If any validation failed, return False
    if validation_failed:
        return False

    # Validation passed for all paths
    return True





