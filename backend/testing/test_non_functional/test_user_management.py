import os
import sys

from dynaconf import Dynaconf
from flask import Flask

from backend.non_functional_block.user_management.user_management import (
    DZUserManagement,
)

module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
sys.path.insert(0, module_dir)



import_name = __name__
static_folder = "frontend/build"
static_url_path = "/"

session = {"profile":{"email":"bhushan.akolkar@dataeaze.io"}, "chatname": "What are the safeguards that", "chatid": 197}

app = Flask(import_name,
            static_folder=static_folder,
            static_url_path=static_url_path)


config_file = "/home/ubuntu/complieaze/bankereaze/backend/config/aws_config.toml"
secret_config_file = "/home/ubuntu/complieaze/bankereaze/backend/config/.secrets.toml"
config =  Dynaconf(settings_files=[config_file, secret_config_file])

user_manager = DZUserManagement(cfg=config,app = app,session=session)

def test_init():
    assert user_manager.session == session
    assert user_manager.app == app

def test_create_user():
    username= "bhushan.akolkar@dataeaze.io"
    firstname= "Bhushan"
    lastname= "Akolkar"
    login_type= "Google"
    with app.app_context():
        res = user_manager.create_user(username=username, firstname=firstname,
        lastname=lastname, login_type=login_type)
    assert res == 35

def test_get_users_list():
    with app.app_context():
        res = user_manager.get_users_list()
    assert res.get_json() is not None

def test_get_user_details():
    with app.app_context():
        res = user_manager.get_user_details()
    assert res.get_json() is not None
    assert res.get_json()["username"] == "bhushan.akolkar@dataeaze.io"
