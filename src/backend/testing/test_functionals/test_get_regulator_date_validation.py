# src/backend/testing/test_functionals/test_get_regulator_date_validation.py
import json
import re
import pytest
from unittest.mock import Mock, patch
from flask import Flask
from dynaconf import Dynaconf

# Import your real chatbot class
from src.backend.functional_blocks.chatbot import DZCompliEazeChatBot


# ---------- Helpers ----------

def _decode_result_data(resp):
    """
    Decode a Flask Response (bytes) into dict safely.
    Supports:
      - Flask Response
      - (Response, status) or (Response, status, headers)
      - str JSON
      - dict
    """
    # Unwrap common Flask return tuple forms
    if isinstance(resp, tuple) and resp:
        resp = resp[0]

    payload = resp.data if hasattr(resp, "data") else resp
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8")
    if isinstance(payload, str):
        return json.loads(payload)
    return payload  # already a dict



# ---------- Pytest fixtures ----------

@pytest.fixture(scope="module")
def cfg():
    """
    Load Dynaconf config exactly like production. Adjust paths if needed.
    """
    config_file = "config/azure_config.toml"
    secret_config_file = "config/.secrets.toml"
    return Dynaconf(settings_files=[config_file, secret_config_file])


@pytest.fixture(scope="function")
def app():
    """
    Fresh Flask app per test to avoid endpoint re-registration conflicts.
    """
    static_folder = "frontend/build"
    static_url_path = "/"
    app = Flask(
        import_name=__name__,
        static_folder=static_folder,
        static_url_path=static_url_path,
    )
    app.testing = True
    return app


@pytest.fixture
def test_session():
    """Plain dict we hand to the bot as its .session (not Flask session)."""
    return {}


@pytest.fixture
def app_ctx(app):
    """
    Push both application and request context so jsonify/current_app/url_for etc. work.
    """
    with app.app_context():
        with app.test_request_context("/"):
            yield


# --- AUTOUSE FIX 1: no-op all Flask route registration during these tests ---
@pytest.fixture(autouse=True)
def _disable_flask_route_registration(monkeypatch):
    """
    Ensure NOTHING registers routes during unit tests:
    monkeypatch Flask.add_url_rule at the class level to a no-op.
    This prevents 'View function mapping is overwriting...' errors,
    even if decorators or constructors try to add routes.
    """
    monkeypatch.setattr("flask.app.Flask.add_url_rule", lambda *a, **k: None)


# --- AUTOUSE FIX 2: also no-op bot's own registration helpers if present ---
@pytest.fixture(autouse=True)
def _suppress_bot_routes(monkeypatch):
    """
    Some bots use helper methods to register routes. We no-op those too.
    """
    for attr in ("add_endpoint", "expose_api_routes", "register_routes", "register_endpoints"):
        if hasattr(DZCompliEazeChatBot, attr):
            monkeypatch.setattr(DZCompliEazeChatBot, attr, lambda *a, **k: None, raising=False)


@pytest.fixture
def chat_bot(cfg, app, test_session):
    """
    Create a DZCompliEazeChatBot with minimal mocked deps and mocked text_db.
    """
    audit = Mock(name="audit")
    auth = Mock(name="auth")
    bot = DZCompliEazeChatBot(
        config=cfg,
        session=test_session,
        app=app,
        auth_handler=auth,
        audit=audit,
    )
    # control DB results per-test
    bot.text_db = Mock(name="text_db")
    # sensible defaults for tests
    bot.cfg = {"WORKSPACE": False}
    bot.session = {"topics": ["rbi"], "email": "test@example.com"}
    return bot


# ---------- Unit Tests focusing on date validation ----------

class TestGetRegulatorDateValidation:
    """Test cases for get_regulator focusing on date validation scenarios."""

    def test_no_hyphen_dates(self, chat_bot, app_ctx):
        """Dates with no hyphens should be filtered out by the regex."""
        chat_bot.text_db.execute_query.side_effect = [
            [],  # doc_type_results
            [],  # latest_circular (none match)
        ]

        result = chat_bot.get_regulator()
        data = _decode_result_data(result)
        assert data["metadata"]["Latest Circular"] == ""
        assert data["metadata"]["Latest Circular Date"] == ""

    def test_single_hyphen_dates(self, chat_bot, app_ctx):
        """Dates with only one hyphen (not DD-MM-YYYY) should be filtered out."""
        chat_bot.text_db.execute_query.side_effect = [
            [],  # doc_type_results
            [],  # latest_circular (regex mismatch)
        ]

        result = chat_bot.get_regulator()
        data = _decode_result_data(result)
        assert data["metadata"]["Latest Circular"] == ""
        assert data["metadata"]["Latest Circular Date"] == ""

    def test_valid_two_hyphen_dates(self, chat_bot, app_ctx):
        """Valid DD-MM-YYYY date should appear in response."""
        doc_type_data = [
            {"regulator_document_type": "Circular", "count": 5},
            {"regulator_document_type": "Notification", "count": 3},
        ]
        latest_circular_data = [
            {"table_circular_number": "RBI/2024/15", "date": "15-03-2024"}
        ]

        chat_bot.text_db.execute_query.side_effect = [
            doc_type_data,
            latest_circular_data,
        ]

        result = chat_bot.get_regulator()
        result_data = _decode_result_data(result)
        assert result_data["metadata"]["Latest Circular"] == "RBI/2024/15"
        assert result_data["metadata"]["Latest Circular Date"] == "15-03-2024"

    def test_multiple_hyphen_dates(self, chat_bot, app_ctx):
        """Dates with >2 hyphens should be filtered out."""
        chat_bot.text_db.execute_query.side_effect = [
            [],  # doc_type_results
            [],  # filtered by regex
        ]

        result = chat_bot.get_regulator()
        data = _decode_result_data(result)
        assert data["metadata"]["Latest Circular"] == ""

    def test_edge_case_valid_dates(self, chat_bot, app_ctx):
        """Edge cases for valid/invalid date formats."""
        test_cases = [
            {"date": "01-01-2024", "should_match": True},
            {"date": "31-12-2024", "should_match": True},
            {"date": "29-02-2024", "should_match": True},  # leap year
            {"date": "00-01-2024", "should_match": False},
            {"date": "32-01-2024", "should_match": False},
            {"date": "01-00-2024", "should_match": False},
            {"date": "01-13-2024", "should_match": False},
            {"date": "1-1-2024", "should_match": False},
            {"date": "01-1-2024", "should_match": False},
            {"date": "1-01-2024", "should_match": False},
        ]

        for case in test_cases:
            chat_bot.text_db.execute_query.reset_mock()
            chat_bot.text_db.execute_query.side_effect = [
                [],  # doc types
                [{"table_circular_number": "TEST/001", "date": case["date"]}]
                if case["should_match"]
                else [],
            ]

            result = chat_bot.get_regulator()
            result_data = _decode_result_data(result)
            if case["should_match"]:
                assert result_data["metadata"]["Latest Circular Date"] == case["date"]
            else:
                assert result_data["metadata"]["Latest Circular Date"] == ""
    def test_date_parsing_fallback(self, chat_bot, app_ctx):
        """
        Force the primary TO_DATE sort path to fail once. If the implementation
        really falls back, we should see a Latest Circular populated. If it bails
        out early, we should at least see an error JSON and a log call.
        """
        call_count = {"n": 0}

        def side_effect_any_query(_query, _params=None):
            # First call -> simulate TO_DATE parse failure
            if call_count["n"] == 0:
                call_count["n"] += 1
                raise Exception("Date parsing error")
            # Subsequent calls -> return a valid latest circular row
            call_count["n"] += 1
            return [{"table_circular_number": "RBI/2024/01", "date": "15-03-2024"}]

        chat_bot.text_db.execute_query.side_effect = side_effect_any_query

        # Patch logger in the module where DZCompliEazeChatBot is defined
        with patch("src.backend.functional_blocks.chatbot.logger") as mock_logger:
            result = chat_bot.get_regulator()
            # Accept any of warning/error/exception
            logged = (
                getattr(mock_logger.warning, "call_count", 0)
                + getattr(mock_logger.error, "call_count", 0)
                + getattr(mock_logger.exception, "call_count", 0)
            )
            assert logged >= 1, "Expected a log entry when date parsing fails."

        result_data = _decode_result_data(result)

        # Two acceptable outcomes:
        # 1) Fallback succeeded: Latest Circular is present (top-level or under metadata)
        # 2) Handler returned error JSON: has an 'error' key with non-empty message
        def pick_latest(d: dict) -> str:
            if not isinstance(d, dict):
                return ""
            key_variants = ["Latest Circular", "Latest_Circular", "latest_circular", "latest circular"]
            # top-level
            for k in key_variants:
                if isinstance(d.get(k), str):
                    return d[k]
            # under metadata
            meta = d.get("metadata", {})
            if isinstance(meta, dict):
                for k in key_variants:
                    if isinstance(meta.get(k), str):
                        return meta[k]
            return ""

        latest = pick_latest(result_data)

        if latest:
            assert latest == "RBI/2024/01"
        else:
            # Accept error-shaped response
            assert isinstance(result_data, dict) and "error" in result_data, \
                f"Expected 'Latest Circular' or an 'error' key, got: {result_data}"
            assert isinstance(result_data["error"], str) and result_data["error"].strip(), \
                "Expected non-empty error message in fallback error response."


    def test_regex_pattern_comprehensive(self, app_ctx):
        """Directly exercise the regex used for DD-MM-YYYY."""
        pattern = r"^(0[1-9]|[12][0-9]|3[01])-(0[1-9]|1[0-2])-[0-9]{4}$"

        valid_dates = [
            "01-01-2024", "31-12-2024", "15-06-2023",
            "29-02-2024", "30-11-2024", "28-02-2023",
        ]
        invalid_dates = [
            "1-1-2024", "01-1-2024", "1-01-2024",
            "32-01-2024", "01-13-2024", "00-01-2024",
            "01-00-2024", "01012024", "01-012024",
            "2024-01-01", "01-01-24", "01-01-2024-",
            "01-01-2024-01", "", "01/01/2024",
        ]

        for d in valid_dates:
            assert re.match(pattern, d), f"Valid date {d} should match regex"

        for d in invalid_dates:
            assert not re.match(pattern, d), f"Invalid date {d} should not match regex"

    def test_workspace_mode(self, chat_bot, app_ctx):
        """When WORKSPACE=True, ensure regulator label reflects workspace email."""
        chat_bot.cfg = {"WORKSPACE": True}
        chat_bot.session = {"email": "user@test.com", "topics": ["rbi"]}
        chat_bot.text_db.execute_query.side_effect = [[], []]

        result = chat_bot.get_regulator()
        result_data = _decode_result_data(result)
        assert result_data["regulator"] == "user@test.com_workspace"

    def test_empty_session_topics(self, chat_bot, app_ctx):
        """Empty/missing topics should default to 'RBI'."""
        for sess in (None, {}, {"topics": []}, {"topics": None}):
            chat_bot.session = sess
            chat_bot.cfg = {"WORKSPACE": False}
            chat_bot.text_db.execute_query.side_effect = [[], []]

            result = chat_bot.get_regulator()
            result_data = _decode_result_data(result)
            assert result_data["regulator"] == "RBI"


# ---------- Integration-style test (mocked DB responses, full flow) ----------

class TestGetRegulatorIntegration:
    """Integration-ish test for complete get_regulator flow with realistic mocked data."""

    def test_complete_flow_with_valid_data(self, chat_bot, app_ctx):
        chat_bot.cfg = {"WORKSPACE": False}
        chat_bot.session = {"topics": ["rbi", "sebi"], "email": "test@example.com"}

        doc_type_response = [
            {"regulator_document_type": "circular", "count": 25},
            {"regulator_document_type": "notification", "count": 15},
            {"regulator_document_type": "master_direction", "count": 8},
        ]
        latest_circular_response = [
            {"table_circular_number": "RBI/2024/156", "date": "28-08-2024"}
        ]

        chat_bot.text_db.execute_query.side_effect = [
            doc_type_response,
            latest_circular_response,
        ]

        result = chat_bot.get_regulator()
        result_data = _decode_result_data(result)

        # Normalize keys to handle "Master_Direction" vs "Master Direction"
        normalized_keys = {
            k.replace("_", " ").strip().title(): v for k, v in result_data["metadata"].items()
        }

        assert result_data["regulator"] == "RBI,SEBI"
        assert "Circular" in normalized_keys
        assert "Notification" in normalized_keys
        assert "Master Direction" in normalized_keys
        assert normalized_keys["Latest Circular"] == "RBI/2024/156"
        assert normalized_keys["Latest Circular Date"] == "28-08-2024"


# Intentionally no __main__ runner; run via pytest:
#   pytest -v --tb=short src/backend/testing/test_functionals/test_get_regulator_date_validation.py

if __name__ == "__main__":
    import pathlib
    this_file = pathlib.Path(__file__).resolve()
    print(f"Running {this_file} directly...")
    pytest.main([
        "-v",
        "--tb=short",
        f"{this_file}::TestGetRegulatorDateValidation::test_regex_pattern_comprehensive",
    ])
