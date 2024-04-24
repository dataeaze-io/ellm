"""module for test api functionality."""

import pytest
import requests


@pytest.fixture()
def api_url():
    return "https://complieaze.ai"


@pytest.fixture()
def token():
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VybmFtZSI6ImJodXNoYW4uYWtvbGthckBkYXRhZWF6ZS5pbyIsImV4cCI6MTcxMjE0MzU1M30.dCOTB_jaD-Iz9V1w7eXzvhU3wk3m3XZfVmqbwaaAHDk"

def test_search(api_url, token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = {"user_input": "What is AML?"}
    response = requests.get(f"{api_url}/search", json=body, headers=headers)
    print(response.json())
    assert response.status_code == 200

def test_action(api_url, token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = {"context_document":"DoR.REG/LIC.No.72/16.05.000/2023-24"}
    response = requests.get(f"{api_url}/action", json=body, headers=headers)
    print(response.json())
    assert response.status_code == 200

def test_references(api_url, token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = {"context_document":"DoR.REG/LIC.No.72/16.05.000/2023-24"}
    response = requests.get(f"{api_url}/action", json=body, headers=headers)
    print(response.json())
    assert response.status_code == 200

def test_changes(api_url, token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = {"context_document":"DoR.REG/LIC.No.72/16.05.000/2023-24"}
    response = requests.get(f"{api_url}/action", json=body, headers=headers)
    print(response.json())
    assert response.status_code == 200
