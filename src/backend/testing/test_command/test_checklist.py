"""module for test checklist command functionality."""

import os
import sys

from dynaconf import Dynaconf
from flask import Flask

from src.backend.authentication.core.handler import authentication_handler
from src.backend.core.handler import (
    command_handler,
)
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot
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

def test_checklist():
    command = command_handler("Checklist",rule="/checklistrule",
    methods=["GET", "POST"], app=app, auth_handler=authorize)
    session={"history":[("What is KYC?", "KYC stands for 'Know Your Customer'. ")]}
    with app.app_context():
        response = command.run(session=session, generator=chat_bot.generator, cfg=cfg)
    assert response.get_json()["content"]["asstresponse"] != "Please make sure that you have something to convert into a checklist!!"
    assert "Know Your Customer" in response.get_json()["content"]["asstresponse"]

