
from dynaconf import Dynaconf
import sys
import os
import pytest

sys.path.insert(0, os.path.abspath("../complieaze/bankereaze"))

from backend.core.handler import (
    embedding_handler,
    generator_handler,
    graphdb_handler,
    vectordb_handler,
)

config_file = "backend/config/aws_config.toml"
secret_config_file = "backend/config/.secrets.toml"

config = Dynaconf(settings_files=[config_file,secret_config_file])















def test_generator(config):
    generator = generator_handler(config=config)
    assert generator.test_connection()
    assert bool(generator.generate_response('what is kyc?'))
    assert isinstance(generator.generate_response('what is kyc?'),str)

def test_embedder(config):
    embedder = embedding_handler(config=config)
    assert embedder.test_connection()
    assert bool(embedder.get_embeddings('what')[0])
    assert isinstance(embedder.get_embeddings('what'),list)
    assert isinstance(embedder.get_embeddings('what')[0],float)

def test_vectordb(config):
    vector = vectordb_handler(config=config,\
                embedding=embedding_handler(config=config))
    assert vector.test_connection()
    assert bool(vector.query_similarity_search_with_score('what is kyc?'))
    assert isinstance(vector.query_similarity_search_with_score('what is kyc?'),list)
    assert isinstance(vector.query_similarity_search_with_score('what is kyc?')[0],tuple)
    assert isinstance(vector.query_similarity_search_with_score('what is kyc?')[0][0].page_content,str)
    assert isinstance(vector.query_similarity_search_with_score('what is kyc?')[0][0].metadata,dict)

def test_graphdb(config):
    graph = graphdb_handler(config=config)
    assert graph.test_connection()
    assert bool(graph.run_query("MATCH (n) RETURN COUNT(n) AS count"))


# test_generator(config)
# test_embedder(config)
# test_vectordb(config)
test_graphdb(config)
