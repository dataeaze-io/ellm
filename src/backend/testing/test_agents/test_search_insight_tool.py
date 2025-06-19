# import os
# import sys

import pytest
from dynaconf import Dynaconf

# Add the directory containing your module to the Python path
# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)




from flask import Flask, session

from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.handler import (
    embedding_handler,
    generator_handler,
    relationaldb_handler,
    vectordb_handler,
)
from src.backend.functional_blocks.workflows.singleagent.react.tools import SearchInsightTool
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot
from src.backend.functional_blocks.rag_handler import DZRAGHandler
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
def commands(config,app,flask_session,meter):
    # meter = DZLLMMeteringManager(cfg=config,
    #                                  app = app,
    #                                  session=flask_session)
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
def generator(config):
    return generator_handler(config=config)

@pytest.fixture()
def embedding(config):
    return embedding_handler(config=config)

@pytest.fixture()
def vectordb(config,embedding):
    return vectordb_handler(config=config,embedding=embedding)

@pytest.fixture()
def rag(config,vectordb,generator):
    return DZRAGHandler(cfg = config,vector_db = vectordb,generator = generator)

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
def meter(config,app,flask_session):
    return DZLLMMeteringManager(cfg=config,
                                     app = app,
                                     session=flask_session)


@pytest.fixture()
def search_insight_tool(flask_session,commands,generator,vectordb,rag,config,embedding,meter,\
                        text_db):

    # Initialize the SearchInsightTool object with actual dependencies
    return SearchInsightTool(
        commands=commands,
        generator=generator,  # You may need to provide appropriate values for these dependencies
        tsession=flask_session,
        vector_db=vectordb,
        rag=rag,
        cfg=config,
        embedding_model=embedding,
        meter=meter,
        text_db = text_db)

def test_instantiation(search_insight_tool):
    assert isinstance(search_insight_tool, SearchInsightTool)

# def test_run_search_mode(search_insight_tool):
#     user_query = "Sample user query"
#     expected_output = "Search results for Sample user query"
#     assert search_insight_tool._run(user_query) == expected_output
