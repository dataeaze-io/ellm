# import os
# import sys

import pytest

# Add the directory containing your module to the Python path
# module_dir = os.path.abspath("/home/ubuntu/complieaze/bankereaze")
# sys.path.insert(0, module_dir)
from datetime import date

from dynaconf import Dynaconf

from src.backend.functional_blocks.workflows.singleagent.react.tools import SystemDateTool


@pytest.fixture()
def config():
    config_file = "bankereaze/backend/config/aws_config.toml"
    secret_config_file = "bankereaze/backend/config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])

@pytest.fixture()
def system_date_tool():
    return SystemDateTool()

def test_basic_functionality(system_date_tool):
    expected_date = date.today().strftime("%d-%m-%Y")
    assert system_date_tool._run() == expected_date

def test_specific_date_input(system_date_tool):
    specific_date = "15-03-2023"
    assert system_date_tool._run(specific_date) != specific_date

def test_null_input(system_date_tool):
    expected_date = date.today().strftime("%d-%m-%Y")
    assert system_date_tool._run(None) == expected_date

# def test_custom_date_format(system_date_tool):
#     custom_format = "%Y-%m-%d"
#     expected_date = date.today().strftime(custom_format)
#     assert system_date_tool._run(custom_format) == expected_date

# def test_invalid_date_format(system_date_tool):
#     with pytest.raises(ValueError):
#         system_date_tool._run("%")
