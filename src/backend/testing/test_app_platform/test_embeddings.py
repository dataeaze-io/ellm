# import sys
# from pathlib import Path

import pytest
from dynaconf import Dynaconf

# Define the directory path
# dir_path = Path("/home/ubuntu/complieaze/bankereaze").resolve()

# # Insert the directory path to the beginning of sys.path
# sys.path.insert(0, str(dir_path))
from src.backend.core.handler import embedding_handler


@pytest.fixture()
def config()-> object:
    """Fixture to set up configuration using Dynaconf.

    Returns
    -------
        Dynaconf: A Dynaconf configuration object.

    """
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

def test_handler(config) -> None:
    """Test case for the embedding handler function.

    Args:
    ----
        config (Dynaconf): A Dynaconf configuration object.

    Returns:
    -------
        None

    """
    assert embedding_handler(config=config)

def test_test_connection(config) -> None:
    """Test case for the test_connection method of the embedding handler.

    Args:
    ----
        config (Dynaconf): A Dynaconf configuration object.

    Returns:
    -------
        None

    """
    embedder = embedding_handler(config=config)
    assert embedder.test_connection()

def test_get_embeddings(config) -> None:
    """Test case for the get_embeddings method of the embedding handler.

    Args:
    ----
        config (Dynaconf): A Dynaconf configuration object.

    Returns:
    -------
        None

    """
    embedder = embedding_handler(config=config)
    embeddings = embedder.get_embeddings("what")
    assert embeddings
    assert isinstance(embeddings,list)
    assert isinstance(embeddings[0],float)

