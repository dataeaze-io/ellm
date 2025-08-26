# import os
# import sys

import pytest
import toml
from dynaconf import Dynaconf

# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)

from src.backend.core.handler import generator_handler


@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

@pytest.fixture()
def dummy_config():
    # Dummy TOML Configuration File
    toml_content = """
    # Dummy TOML Configuration File

    PLATFORM = 'AS'

    [GENERATOR]
    MODEL_API = "BedrockChat"
    # MODEL_ID = 'anthropic.claude-v2'
    MODEL_ID = 'anthropic.claude-3-sonnet-20240229-v1:0'
    REGION_NAME = 'us-west-2'
    TEMPERATURE = 0.01
    MAX_TOKENS = 2048
    """
    return toml.loads(toml_content)

def test_handler(config) -> None:
    assert generator_handler(config=config)

    dummy_toml_content = """ PLATFORM = 'AW'

    [GENERATOR]
    MODEL_API = "BedrockChat" """
    dummy_config_data = toml.loads(dummy_toml_content)
    assert not generator_handler(config=dummy_config_data)

    dummy_toml_content = """ PLATFORM = 'AWS'

    [GENERATOR]
    MODEL_API = "BedrockCha" """
    dummy_config_data = toml.loads(dummy_toml_content)
    assert not generator_handler(config=dummy_config_data)


def test_test_connection(config) -> None:
    generator = generator_handler(config=config)
    assert generator.test_connection()


def test_generate_response(config) -> None:
    generator = generator_handler(config=config)
    response = generator.generate_response("what is kyc?",feature = "QUESTION_ANSWERING")
    assert isinstance(response, str)
    assert len(response) > 0

