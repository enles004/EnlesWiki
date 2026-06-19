import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.enles_wiki.llm.enles_generator import EnlesGenerator


class TestBatchResponseParsing:
    def _parse(self, content: str, batch_size: int = 3):
        return EnlesGenerator._parse_batch_response(content, batch_size)

    def test_standard_format(self):
        content = """--- ITEM 0 ---
SUMMARY: Handles login
PURPOSE: Authenticate user
DOMAIN: auth
LAYER: service
RESPONSIBILITIES: create, read
DEPENDENCIES: jwt, bcrypt
SIDE_EFFECTS: log, http
RELATED_FLOWS: login_flow, session_flow
CONFIDENCE: 0.9
DOCSTRING: Authenticate a user with credentials
--- ITEM 1 ---
SUMMARY: Logs out user
PURPOSE: End session
DOMAIN: auth
LAYER: service
RESPONSIBILITIES: delete
DEPENDENCIES: redis
SIDE_EFFECTS: log
RELATED_FLOWS: logout_flow
CONFIDENCE: 0.8
DOCSTRING: Log out the current user
--- ITEM 2 ---
SUMMARY: Registers user
PURPOSE: Create account
DOMAIN: auth
LAYER: service
RESPONSIBILITIES: create
DEPENDENCIES: db
SIDE_EFFECTS: log, email
RELATED_FLOWS: register_flow
CONFIDENCE: 0.7
DOCSTRING: Register a new user account"""
        results = self._parse(content, 3)
        assert len(results) == 3
        doc0, meta0 = results[0]
        assert meta0.summary == "Handles login"
        assert meta0.domain == "auth"
        assert meta0.side_effects == ["log", "http"]
        assert meta0.related_flows == ["login_flow", "session_flow"]
        assert meta0.confidence == 0.9
        assert doc0 == "Authenticate a user with credentials"

    def test_malformed_item_gets_empty(self):
        content = """--- ITEM 0 ---
SUMMARY: Good item
PURPOSE: test
DOMAIN: general
LAYER: unknown
CONFIDENCE: 0.5
--- ITEM 1 ---
GARBAGE LINE WITHOUT KEY
--- ITEM 2 ---
SUMMARY: Another good item
PURPOSE: test2
DOMAIN: general
LAYER: unknown
CONFIDENCE: 0.6"""
        results = self._parse(content, 3)
        assert len(results) == 3
        _, meta0 = results[0]
        assert meta0.summary == "Good item"
        _, meta1 = results[1]
        assert meta1.confidence == 0.0
        _, meta2 = results[2]
        assert meta2.summary == "Another good item"

    def test_missing_items_filled(self):
        content = """--- ITEM 0 ---
SUMMARY: Only item
PURPOSE: test
DOMAIN: general
LAYER: unknown
CONFIDENCE: 0.5"""
        results = self._parse(content, 3)
        assert len(results) == 3
        _, meta1 = results[1]
        assert meta1.confidence == 0.0

    def test_extra_whitespace(self):
        content = """
---  ITEM  0  ---
  SUMMARY:  Whitespace test
  PURPOSE:  test
  DOMAIN:  general
  LAYER:  unknown
  CONFIDENCE:  0.5
"""
        results = self._parse(content, 1)
        assert len(results) == 1
        _, meta0 = results[0]
        assert meta0.summary == "Whitespace test"

    def test_empty_content_returns_defaults(self):
        results = self._parse("", 2)
        assert len(results) == 2
        for _, meta in results:
            assert meta.confidence == 0.0

    def test_side_effects_parsed(self):
        content = """--- ITEM 0 ---
SUMMARY: test
PURPOSE: test
DOMAIN: general
LAYER: unknown
SIDE_EFFECTS: log, write, http
CONFIDENCE: 0.5"""
        results = self._parse(content, 1)
        _, meta = results[0]
        assert meta.side_effects == ["log", "write", "http"]

    def test_related_flows_parsed(self):
        content = """--- ITEM 0 ---
SUMMARY: test
PURPOSE: test
DOMAIN: general
LAYER: unknown
RELATED_FLOWS: flow_a, flow_b
CONFIDENCE: 0.5"""
        results = self._parse(content, 1)
        _, meta = results[0]
        assert meta.related_flows == ["flow_a", "flow_b"]
