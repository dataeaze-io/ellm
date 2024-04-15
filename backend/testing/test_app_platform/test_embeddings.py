import os
import sys

import pytest
from dynaconf import Dynaconf

module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)

from backend.core.handler import embedding_handler


@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

def test_handler(config):
    assert embedding_handler(config=config)

def test_test_connection(config):
    embedder = embedding_handler(config=config)
    assert embedder.test_connection()

def test_get_embeddings(config):
    embedder = embedding_handler(config=config)
    embeddings = embedder.get_embeddings("what")
    assert embeddings
    assert isinstance(embeddings,list)
    assert isinstance(embeddings[0],float)

