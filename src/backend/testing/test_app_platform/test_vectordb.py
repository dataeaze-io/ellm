# import os
# import sys

import pytest
from dynaconf import Dynaconf

# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)

from src.backend.core.handler import embedding_handler, vectordb_handler


@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

def embeddings_model(config):
    return embedding_handler(config=config)


def test_handler(config) -> None:
    embedding=embeddings_model(config)
    assert vectordb_handler(config=config,embedding=embedding)

def test_test_connection(config) -> None:
    embedding=embeddings_model(config)
    vector = vectordb_handler(config=config,embedding=embedding)
    assert vector.test_connection()

def test_query_similarity_search_with_score(config) -> None:
    embedding=embeddings_model(config)
    vector = vectordb_handler(config=config,embedding=embedding)
    assert bool(vector.query_similarity_search_with_score("what is kyc?"))
    assert isinstance(vector.query_similarity_search_with_score("what is kyc?"),list)
    assert isinstance(vector.query_similarity_search_with_score("what is kyc?")[0],tuple)
    assert isinstance(vector.query_similarity_search_with_score("what is kyc?")[0][0].page_content,str)
    assert isinstance(vector.query_similarity_search_with_score("what is kyc?")[0][0].metadata,dict)
