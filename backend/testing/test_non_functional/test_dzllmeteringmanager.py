import os
import sys
from datetime import datetime

import pytest
from dynaconf import Dynaconf
from flask import Flask, session

from backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from backend.non_functional_block.metering.llm_metering_manager_handler import (
    DZLLMMeteringManagerHandler,
)
from backend.non_functional_block.metering.tokens_counter import DZTokenCounter

# Add the directory containing your module to the Python path
module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)


@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

@pytest.fixture()
def app():
    import_name = __name__
    static_folder = "frontend/build"
    static_url_path = "/"

    app = Flask(import_name,
                static_folder=static_folder,
                static_url_path=static_url_path)
    return app

@pytest.fixture()
def metering(config,app):
    metering = DZLLMMeteringManager(cfg=config,app=app,session=session)
    return metering

@pytest.fixture()
def token_counter(config):
    generator_name = "gpt-3.5-turbo-16k"
    generator_api_key = config["ON_PREMISE"]["OPENAI_API_KEY"]
    token_counter = DZTokenCounter(model_name=generator_name,
                                            api_key=generator_api_key)
    return token_counter

def test_handler(config):
    metering = DZLLMMeteringManagerHandler(cfg=config)
    assert metering
    assert isinstance(metering, DZLLMMeteringManagerHandler)

def test_initialize(config,metering,app):
    assert metering.session == session
    assert metering.app == app
    assert metering.cfg == config
    assert metering.GENERATOR_NAME == "gpt-3.5-turbo-16k"
    assert config["ON_PREMISE"]["OPENAI_API_KEY"] == metering.GENERATOR_API_KEY
    assert isinstance(metering, DZLLMMeteringManager)


def test_get_counts(metering):
    # test get_counts with dummy id and timestamp
    user_id = "test@gmail.com"
    timestamp = str(datetime.today().strftime("%Y-%m-%d"))
    counts = metering.get_counts(login_user_id=user_id, timestamp=timestamp)
    assert isinstance(counts, list)
    assert metering.get_counts(login_user_id=user_id,timestamp=timestamp)
    assert isinstance(metering.get_counts(login_user_id=user_id,timestamp=timestamp)[0],int)
    assert metering.get_counts(login_user_id=user_id,timestamp=timestamp)[0] == 0


def test_update(metering):
    pass


