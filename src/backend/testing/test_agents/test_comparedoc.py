import json
import os
import sys
import unittest
from flask import Flask

# Add project root (adjust if needed)
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.backend.functional_blocks.workflows.singleagent.react.tools import (  # noqa: E402
    DocumentComparisonTool,
)


def _parse_tool_result(result) -> dict:
    if isinstance(result, dict):
        return result
    if hasattr(result, "get_json"):
        data = result.get_json(silent=True)
        if data is not None:
            return data
    if hasattr(result, "data"):
        return json.loads(result.data.decode("utf-8"))
    if isinstance(result, str):
        return json.loads(result)
    raise TypeError(f"Unsupported result type: {type(result)}")


class TestDocumentComparisonTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Flask(__name__)
        cls.app.config["TESTING"] = True
        cls.ctx = cls.app.app_context()
        cls.ctx.push()
        cls.tool = DocumentComparisonTool()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.pop()

    def test_tool_creation(self):
        self.assertIsNotNone(self.tool)
        self.assertTrue(getattr(self.tool, "name", "") != "")
        self.assertTrue(getattr(self.tool, "description", "") != "")

    def _run_and_assert_ok(self, query_text: str):
        result = self.tool._run(user_query=query_text)
        parsed = _parse_tool_result(result)
        self.assertIsInstance(parsed, dict)
        # Optional: assert common keys if stable
        # for key in ("status", "command", "message"):
        #     self.assertIn(key, parsed)

    def test_queries(self):
        ok_queries = [
            "Compare document A with document B",
            "What are the differences between these two files?",
            "Find changes between version 1 and version 2",
            "",
            "Compare financial reports Q1 vs Q2 and highlight key changes",
            "Analyze document differences with detailed explanation",
            "Compare PDF documents for regulatory compliance",
            "Document comparison with émotions and 中文",
            " ",
        ]
        for q in ok_queries:
            with self.subTest(q=q):
                self._run_and_assert_ok(q)

    def test_none_query_handled_gracefully(self):
        result = self.tool._run(user_query=None)
        parsed = _parse_tool_result(result)
        self.assertIsInstance(parsed, dict)


if __name__ == "__main__":
    unittest.main()
