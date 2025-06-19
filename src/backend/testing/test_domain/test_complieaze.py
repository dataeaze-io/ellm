"""module for test domain functionality."""

import os
import sys

from flask import Flask

from src.backend.domain.complieaze import DzComplieaze
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot
from src.backend.non_functional_block.audit.llm_audit_manager import DZLLMAuditManager
from src.backend.non_functional_block.usage_limit_controller.usage_limit_controller import (
    DZUsageLimitController,
)
from src.backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)
from dotenv import load_dotenv
load_dotenv()

secret_config_file = os.getenv('SECRET_CONFIG_FILE')

module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)


config_file = "backend/config/aws_config.toml"


complieaze_manager = DzComplieaze(__name__,
                   static_folder="frontend/build",
                   static_url_path="/",
                   config_file=config_file,
                   secret_config_file=secret_config_file)


def test_app_configuration():
    assert complieaze_manager.app.config["DEBUG"] is True
    assert complieaze_manager.app.config["SESSION_PERMANENT"] is False
    assert complieaze_manager.app.config["SESSION_TYPE"] == "filesystem"
    assert complieaze_manager.app.config["SESSION_USE_SIGNER"] is True

def test_initialize():
    assert isinstance(complieaze_manager.audit, DZLLMAuditManager)
    assert isinstance(complieaze_manager.user_management, DZUserManagement)
    assert isinstance(complieaze_manager.usage_limit_control, DZUsageLimitController)
    assert isinstance(complieaze_manager.chat_bot, DZCompliEazeChatBot)

def test_get_application():
    assert isinstance(complieaze_manager.get_application(), Flask)






