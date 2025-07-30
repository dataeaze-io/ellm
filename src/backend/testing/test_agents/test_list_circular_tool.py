# import os
# import sys

import pytest

# # Add the directory containing your module to the Python path
# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)




from dynaconf import Dynaconf
from flask import Flask, session

from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.handler import metadata_handler, relationaldb_handler
from src.backend.functional_blocks.workflows.singleagent.react.tools import ListCircularsTool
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

@pytest.fixture()
def flask_session():
    return session

@pytest.fixture()
def commands(config,app,flask_session):
    meter = DZLLMMeteringManager(cfg=config,
                                     app = app,
                                     session=flask_session)
    audit = DZLLMAuditManager(cfg=config)

    user_management = DZUserManagement(cfg=config,
                                                 app=app,
                                                 session=flask_session)

    authorize = authentication_handler(cfg=config,
                                                 app=app, audit = audit,
                                                 user_management=user_management,
                                                 session=flask_session)

    chat_bot = DZCompliEazeChatBot(config=config,
                                            session=flask_session,
                                            app=app,
                                            meter=meter,
                                            auth_handler = authorize)
    return chat_bot.commands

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
def list_circulars_tool(metadata_df,text_db,commands):
    return ListCircularsTool(metadata_df=metadata_df, text_db=text_db, commands=commands)

def test_instantiation(list_circulars_tool):
    assert isinstance(list_circulars_tool, ListCircularsTool)

# def test_no_dates_specified(list_circulars_tool):
#     expected_output = "Compliance results for None to None"
#     assert list_circulars_tool._run() == expected_output

# def test_single_date_specified(list_circulars_tool):
#     input_dates = "01-01-2022"
#     expected_output = "Compliance results for 01-01-2022 to None"
#     assert list_circulars_tool._run(input_dates) == expected_output
