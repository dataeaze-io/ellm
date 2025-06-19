# import os
# import sys

import pytest

# Add the directory containing your module to the Python path
# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)





from dynaconf import Dynaconf
from flask import Flask, session

from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.handler import graphdb_handler, relationaldb_handler
from src.backend.functional_blocks.workflows.singleagent.react.tools import ReferenceInsightTool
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
def tsession():
    return session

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
def graph_db(config):
    return graphdb_handler(config=config)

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
def reference_insight_tool(commands,graph_db,tsession,config):
    # Creating instances of command, graph_db, and session
    reference_command = commands
    graph_db = graph_db
    session = tsession

    # Creating the ReferenceInsightTool object with real instances
    return ReferenceInsightTool(commands=reference_command, graph_db=graph_db,\
        tsession=session,text_db=text_db,cfg=config,)

def test_instantiation(reference_insight_tool):
    assert isinstance(reference_insight_tool, ReferenceInsightTool)

# def test_basic_functionality(reference_insight_tool):
# #     circular_number = "123"
#     circular_number = "No circular number"
# #     expected_output = "References for 123"
#     assert reference_insight_tool.run(circular_number)
