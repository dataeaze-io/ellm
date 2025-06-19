import os
import sys

from dynaconf import Dynaconf
from flask import Flask

from src.backend.authentication.core.handler import authentication_handler
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot
from src.backend.functional_blocks.state_db_manager import DZStateDBManager
from src.backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from src.backend.non_functional_block.metering.llm_metering import DZLLMMeteringManager
from src.backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)

module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)

session={}
config_file = "backend/config/aws_config.toml"
secret_config_file = "backend/config/.secrets.toml"

cfg = Dynaconf(settings_files=[config_file,secret_config_file])

static_folder = "frontend/build"
static_url_path="/"

app = Flask(import_name = __name__,
                         static_folder = static_folder,
                         static_url_path=static_url_path)

meter = DZLLMMeteringManager(cfg=cfg,
                                     app = app,
                                     session=session)

audit = DZLLMAuditManager(cfg=cfg)

user_management = DZUserManagement(cfg=cfg,
                                            app=app,
                                            session=session)
authorize = authentication_handler(cfg=cfg,
                                            app=app, audit = audit,
                                            user_management=user_management,
                                            session=session)
chat_bot = DZCompliEazeChatBot(config=cfg,
                                    session=session,
                                    app=app,
                                    meter=meter,
                                    auth_handler = authorize)



class TestFunctionals:

    def test_rag_search_response(self: "TestFunctionals"):
        question = "What is AML?"
        RETRIEVE_NO_CHUNKS = 4
        res = chat_bot.rag.search_response(question=question,
        RETRIEVE_NO_CHUNKS=RETRIEVE_NO_CHUNKS)
        assert len(res[0])==4
        assert isinstance(res[1], str)
        assert "Anti-Money Laundering".lower() in res[1].lower()

    def test_rag_chat_response(self: "TestFunctionals"):
        question = "What is AML?"
        RETRIEVE_NO_CHUNKS = 4
        history = []
        res = chat_bot.rag.chat_response(question=question,
        RETRIEVE_NO_CHUNKS=RETRIEVE_NO_CHUNKS, history=history)
        assert isinstance(res, str) and "An error occurred in chat_response" not in res
        assert "Anti-Money Laundering".lower() in res.lower()

    def test_state_db(self: "TestFunctionals"):
        rdbms_name = cfg["RDBMS.USER"]["RDBMS_NAME"]
        username = cfg["RDBMS.USER"]["USERNAME"]
        password = cfg["RDBMS_PASSWORD"]["USER_PASSWORD"]
        host = cfg["RDBMS.USER"]["HOST"]
        database_name = cfg["RDBMS.USER"]["DATABASE_NAME"]
        RDBMS_USER_MANAGEMENT_URL = f"{rdbms_name}://{username}:{password}@{host}"
        RDBMS_USER_MANAGEMENT_DB = database_name
        db_manager = DZStateDBManager(RDBMS_USER_MANAGEMENT_URL,RDBMS_USER_MANAGEMENT_DB)
        result = db_manager.execute_query("SELECT user_name FROM cfg_users")
        assert result is not None


    def test_chat_bot(self: "TestFunctionals"):
        user_input = "@Accounting Standards"
        res = chat_bot.get_topic_response(user_input=user_input)
        assert res == "Now you can ask your query about Accounting Standard \
                    guidelines prescribed by RBI"
        assert chat_bot.app == app
        assert chat_bot.session == session













