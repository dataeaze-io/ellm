import pytest

# import os
# import sys

# current_path = os.getcwd()
# print("Current working directory:", current_path)

# # Add the directory containing your module to the Python path
# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)

# current_path = os.getcwd()
# print("Current working directory:", current_path)

from dynaconf import Dynaconf
from flask import Flask, session

from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.handler import (
    generator_handler,
    metadata_handler,
    relationaldb_handler,
)
from src.backend.functional_blocks.workflows.singleagent.react.tools import ActionsTool
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot
from src.backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from src.backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from src.backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)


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

# @pytest.fixture
# def meter(config):

@pytest.fixture()
def commands(config,app):
    meter = DZLLMMeteringManager(cfg=config,
                                     app = app,
                                     session=session)
    audit = DZLLMAuditManager(cfg=config)

    user_management = DZUserManagement(cfg=config,
                                                 app=app,
                                                 session=session)

    authorize = authentication_handler(cfg=config,
                                                 app=app, audit = audit,
                                                 user_management=user_management,
                                                 session=session)

    chat_bot = DZCompliEazeChatBot(config=config,
                                            session=session,
                                            app=app,
                                            meter=meter,
                                            auth_handler = authorize)
    return chat_bot.commands

@pytest.fixture()
def generator(config):
    return generator_handler(config=config)

@pytest.fixture()
def metadata_df(config):
    return metadata_handler(config=config)

@pytest.fixture()
def text_db(config):
    text_database_name=str(config["RDBMS"]["TEXTDB"]["CLASS_NAME"]),
    rdbms_name=str(config["RDBMS"]["TEXTDB"]["RDBMS_NAME"]),
    username=str(config["RDBMS"]["TEXTDB"]["USERNAME"]),
    password=str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"]),
    host=str(config["RDBMS"]["TEXTDB"]["HOST"]),
    port=int(config["RDBMS"]["TEXTDB"]["PORT"]),
    database_name=str(config["RDBMS"]["TEXTDB"]["DATABASE_NAME"]),    
    return relationaldb_handler(text_database_name,rdbms_name,username,
                         password,host,port,database_name)

@pytest.fixture()
def actions_tool(commands, metadata_df, text_db, tsession):
    return ActionsTool(commands=commands, metadata_df=metadata_df, text_db=text_db, tsession=tsession)


def test_initialization_with_parameters(commands, metadata_df, text_db):
    action_tool = ActionsTool(commands = commands,
                        tsession=session,
                        text_db = text_db,
                        metadata_df=metadata_df)
    assert action_tool.commands == commands
    assert action_tool.tsession == session
    # assert (action_tool.metadata_df == metadata_df).all().all()
    assert action_tool.text_db == text_db


