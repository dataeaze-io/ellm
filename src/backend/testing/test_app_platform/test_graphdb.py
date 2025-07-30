# import os
# import sys

import pytest
from dynaconf import Dynaconf

# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)

from src.backend.core.handler import graphdb_handler


@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

def test_handler(config) -> None:
    assert graphdb_handler(config=config)

def test_test_connection(config) -> None:
    graph = graphdb_handler(config=config)
    assert graph.test_connection()

def test_run_query(config) -> None:
    graph = graphdb_handler(config=config)
    assert bool(graph.run_query("MATCH (n) RETURN COUNT(n) AS count"))


