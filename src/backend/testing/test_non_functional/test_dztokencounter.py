import os
import sys

import pytest
from dynaconf import Dynaconf

from src.backend.non_functional_block.metering.tokens_counter import DZTokenCounter

# Add the directory containing your module to the Python path
module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)



@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

def test_init_token_counter(config):
    generator_name = "gpt-3.5-turbo-16k"
    generator_api_key = config["ON_PREMISE"]["OPENAI_API_KEY"]
    token_counter = DZTokenCounter(model_name=generator_name,
                                            api_key=generator_api_key)
    assert token_counter
    assert isinstance(token_counter, DZTokenCounter)

def test_count_tokens(config):
    generator_name = "gpt-3.5-turbo-16k"
    generator_api_key = config["ON_PREMISE"]["OPENAI_API_KEY"]
    token_counter = DZTokenCounter(model_name=generator_name,
                                            api_key=generator_api_key)
    assert token_counter.count_tokens("what is kyc?")
    assert isinstance(token_counter.count_tokens("what is kyc?"),int)
