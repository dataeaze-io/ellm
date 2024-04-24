import os
import sys

from dynaconf import Dynaconf
from flask import Flask

from backend.non_functional_block.usage_limit_controller.usage_limit_controller import (
    DZUsageLimitController,
)

module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)


import_name = __name__
static_folder = "frontend/build"
static_url_path = "/"

session = {"profile":{"email":"vaishnavi.avhad@dataeaze.io"}}

app = Flask(import_name,
            static_folder=static_folder,
            static_url_path=static_url_path)


config_file = "/home/ubuntu/complieaze/bankereaze/backend/config/aws_config.toml"
secret_config_file = "/home/ubuntu/complieaze/bankereaze/backend/config/.secrets.toml"
config =  Dynaconf(settings_files=[config_file, secret_config_file])

usage_controller = DZUsageLimitController(cfg=config,app = app,session=session)

def test_init():
    assert usage_controller.session == session
    assert usage_controller.app == app

def test_get_plans_list():
    with app.app_context():
        res = usage_controller.get_plans_list()
    assert res is not None

def test_get_user_current_plan():
    with app.app_context():
        res = usage_controller.get_user_current_plan()
    assert res is not None

def test_get_user_plan_usage():
    with app.app_context():
        res = usage_controller.get_user_plan_usage()
    assert res is not None
    assert res.get_json()["message"] == "User plan usage retrieved successfully."

def test_check_plan_limit_reached_for_user():
    with app.app_context():
        res = usage_controller.check_plan_limit_reached_for_user()
    assert res is not None
    assert "data" in res.get_json()
