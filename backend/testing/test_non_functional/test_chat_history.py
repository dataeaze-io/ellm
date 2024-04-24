import os
import sys

from dynaconf import Dynaconf
from flask import Flask

from backend.non_functional_block.chat_history.llm_chat_history import DZChatHistory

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

chat_manager = DZChatHistory(cfg=config,app = app,session=session)

def test_init():
    assert chat_manager.session == session
    assert chat_manager.app == app

def test_get_chats_for_user():
    with app.app_context():
        res = chat_manager.get_chats_for_user()
    assert res.get_json() is not None
    assert res.get_json()["chats"][0]["id"] == 197
    assert res.get_json()["chats"][0]["name"] == "What are the safeguards that"

def test_get_specific_chats():
    with app.app_context():
        res = chat_manager.get_specific_chats()
    assert res.get_json() is not None
    assert res.get_json()["messages"][0]["chat"][0]["isUser"] is True

def test_save_chat():
    with app.app_context():
        username= session.get("profile", {}).get("email")
        data = {"chat": [{"text": "What are the safeguards that banks should take for preventing misuse of lost/stolen cards?", "isUser": True}, {"text": {"type": "span", "key": None, "ref": None, "props": {"children": [{"type": "div", "key": None, "ref": None, "props": {"dangerouslySetInnerHTML": {"__html": "<p>According to the given context, the safeguards that banks should take for preventing misuse of lost/stolen cards are:</p>\n\n<ul>\n  <li>On receipt of notification of the loss, theft or copying of the card, the bank shall take all action open to it to stop any further use of the card.</li>\n  <li>Banks may consider issuing:\n    <ol>\n      <li>Cards with photographs of the cardholder</li>\n      <li>Cards with PIN</li>\n      <li>Signature laminated cards or any other advanced methods that may evolve from time to time</li>\n    </ol>\n  </li>\n  <li>Put in place a robust mechanism for seamless reporting of lost/stolen cards, which can be accessed through multiple channels (website, phone banking, SMS, IVR etc.)</li>\n</ul>"}}, "_owner": None}, {"type": "br", "key": None, "ref": None, "props": {}, "_owner": None}, {"type": "div", "key": None, "ref": None, "props": {"children": {"type": "table", "key": None, "ref": None, "props": {"className": "pdf-table", "children": [{"type": "thead", "key": None, "ref": None, "props": {"children": {"type": "tr", "key": None, "ref": None, "props": {"children": [{"type": "th", "key": None, "ref": None, "props": {"children": "Sr. Number"}, "_owner": None}, {"type": "th", "key": None, "ref": None, "props": {"children": "PDF Name"}, "_owner": None}, {"type": "th", "key": None, "ref": None, "props": {"children": "Page Number"}, "_owner": None}, {"type": "th", "key": None, "ref": None, "props": {"children": "Date"}, "_owner": None}]}, "_owner": None}}, "_owner": None}, {"type": "tbody", "key": None, "ref": None, "props": {"children": [{"type": "tr", "key": "0", "ref": None, "props": {"children": [{"type": "td", "key": None, "ref": None, "props": {"children": 1}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": {"type": "a", "key": None, "ref": None, "props": {"href": "https://complieaze.ai:8000/tmp/e384fae2-0ee2-49e9-bec3-a6d61d2a96ff.pdf#page=9", "children": "Customer Protection – Limiting Liability of Customers in Unauthorised Electronic Banking Transactions"}, "_owner": None}}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "9"}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "06.7.2017"}, "_owner": None}]}, "_owner": None}, {"type": "tr", "key": "1", "ref": None, "props": {"children": [{"type": "td", "key": None, "ref": None, "props": {"children": 2}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": {"type": "a", "key": None, "ref": None, "props": {"href": "https://complieaze.ai:8000/tmp/fe9f9397-eb7e-4ee4-9f9e-a0c31df23c85.pdf#page=10", "children": "First Bi-monthly Monetary Policy Statement 2015-16 – Issue of Credit Cards by Scheduled Urban Cooperative Banks"}, "_owner": None}}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "10"}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "30.4.2015"}, "_owner": None}]}, "_owner": None}, {"type": "tr", "key": "2", "ref": None, "props": {"children": [{"type": "td", "key": None, "ref": None, "props": {"children": 3}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": {"type": "a", "key": None, "ref": None, "props": {"href": "https://complieaze.ai:8000/tmp/18962895-344f-4b4a-bce7-55149ef459dc.pdf#page=9", "children": "Customer Protection - Limiting Liability of Customers of Co-operative Banks in Unauthorised Electronic Banking Transactions"}, "_owner": None}}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "9"}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "14.12.2017"}, "_owner": None}]}, "_owner": None}, {"type": "tr", "key": "3", "ref": None, "props": {"children": [{"type": "td", "key": None, "ref": None, "props": {"children": 4}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": {"type": "a", "key": None, "ref": None, "props": {"href": "https://complieaze.ai:8000/tmp/bd62c1a6-dd3e-4233-8707-ca380a8225d1.pdf#page=2", "children": "Card Payments – Relaxation in requirement of Additional Factor of Authentication for small value card present transactions"}, "_owner": None}}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "2"}, "_owner": None}, {"type": "td", "key": None, "ref": None, "props": {"children": "14.5.2015"}, "_owner": None}]}, "_owner": None}]}, "_owner": None}]}, "_owner": None}}, "_owner": None}, {"type": {"displayName": "FontAwesomeIcon", "propTypes": {}, "defaultProps": {"border": False, "className": "", "mask": None, "maskId": None, "fixedWidth": False, "inverse": False, "flip": False, "icon": None, "listItem": False, "pull": None, "pulse": False, "rotation": None, "size": None, "spin": False, "spinPulse": False, "spinReverse": False, "beat": False, "fade": False, "beatFade": False, "bounce": False, "shake": False, "symbol": False, "title": "", "titleId": None, "transform": None, "swapOpacity": False}}, "key": None, "ref": None, "props": {"icon": {"prefix": "fas", "iconName": "volume-high", "icon": [640, 512, [128266, "volume-up"], "f028", "M533.6 32.5C598.5 85.3 640 165.8 640 256s-41.5 170.8-106.4 223.5c-10.3 8.4-25.4 6.8-33.8-3.5s-6.8-25.4 3.5-33.8C557.5 398.2 592 331.2 592 256s-34.5-142.2-88.7-186.3c-10.3-8.4-11.8-23.5-3.5-33.8s23.5-11.8 33.8-3.5zM473.1 107c43.2 35.2 70.9 88.9 70.9 149s-27.7 113.8-70.9 149c-10.3 8.4-25.4 6.8-33.8-3.5s-6.8-25.4 3.5-33.8C475.3 341.3 496 301.1 496 256s-20.7-85.3-53.2-111.8c-10.3-8.4-11.8-23.5-3.5-33.8s23.5-11.8 33.8-3.5zm-60.5 74.5C434.1 199.1 448 225.9 448 256s-13.9 56.9-35.4 74.5c-10.3 8.4-25.4 6.8-33.8-3.5s-6.8-25.4 3.5-33.8C393.1 284.4 400 271 400 256s-6.9-28.4-17.7-37.3c-10.3-8.4-11.8-23.5-3.5-33.8s23.5-11.8 33.8-3.5zM301.1 34.8C312.6 40 320 51.4 320 64V448c0 12.6-7.4 24-18.9 29.2s-25 3.1-34.4-5.3L131.8 352H64c-35.3 0-64-28.7-64-64V224c0-35.3 28.7-64 64-64h67.8L266.7 40.1c9.4-8.4 22.9-10.4 34.4-5.3z"]}, "spin": False, "style": {"marginLeft": "5px", "cursor": "pointer", "opacity": 1}, "disabled": False, "border": False, "className": "", "mask": None, "maskId": None, "fixedWidth": False, "inverse": False, "flip": False, "listItem": False, "pull": None, "pulse": False, "rotation": None, "size": None, "spinPulse": False, "spinReverse": False, "beat": False, "fade": False, "beatFade": False, "bounce": False, "shake": False, "symbol": False, "title": "", "titleId": None, "transform": None, "swapOpacity": False}, "_owner": None}]}, "_owner": None}}]}
        with app.app_context():
            res = chat_manager.save_chat_method(username=username, data= data)
        assert res[0]["message"] == "Chat saved successfully"

def test_delete_chat():
    username = "bhushan.akolkar@dataeaze.io"
    chat_id = chat_manager.chat_handler.db_manager.execute_query("SELECT chat_id FROM chat_master WHERE username = 'bhushan.akolkar@dataeaze.io' ORDER BY chat_id DESC limit 1;")[0][0]
    chat_name = chat_manager.chat_handler.db_manager.execute_query("SELECT chatname FROM chat_master WHERE username = 'bhushan.akolkar@dataeaze.io' ORDER BY chat_id DESC limit 1;")[0][0]
    with app.app_context():
        res = chat_manager.chat_handler.delete_chat(chat_id, chat_name,username)
    assert res["deleted_chat_id"] == chat_id

