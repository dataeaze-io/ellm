import pytest

from dynaconf import Dynaconf
from flask import Flask, session

from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.handler import generator_handler, graphdb_handler,relationaldb_handler
from src.backend.functional_blocks.workflows.singleagent.react.tools import ChangesInsightTool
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


# @pytest.fixture
# def changes_insight_tool(commands=commands, graph_db=graph_db, tsession=session, generator=generator):
#     return ChangesInsightTool(commands=commands, graph_db=graph_db, tsession=tsession, generator=generator)


def test_initialization_with_parameters(commands,graph_db,generator,config,text_db):
    changes_insight_tool = ChangesInsightTool(commands=commands, graph_db=graph_db, \
        tsession=session, generator=generator,
        text_db=text_db,cfg=config,)
    assert changes_insight_tool.commands == commands
    assert changes_insight_tool.graph_db == graph_db
    assert changes_insight_tool.tsession == session
    assert changes_insight_tool.generator == generator

# def test_run_with_circular_number(commands, graph_db, generator):
#     changes_insight_tool = ChangesInsightTool(commands=commands, graph_db=graph_db, tsession=session, generator=generator)
#     result = changes_insight_tool._run(circular_number="12345")
#     assert result == "Success"

# def test_run_without_circular_number(commands, graph_db, generator):
#     changes_insight_tool = ChangesInsightTool(commands=commands, graph_db=graph_db, tsession=session, generator=generator)
#     result = changes_insight_tool._run()
#     assert result == "No circular number"


# def test_initialization_without_parameters():
#         changes_insight_tool = ChangesInsightTool()

#         assert changes_insight_tool.commands == {}
#         assert changes_insight_tool.graph_db is None
#         assert changes_insight_tool.tsession is None
#         assert changes_insight_tool.generator is None



