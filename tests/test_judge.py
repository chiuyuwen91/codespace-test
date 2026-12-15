"""Offline tests for the hard rules in backend/judge.py.

No Cognee, no network, no keys: cognee is replaced by an empty stub module
and the LLM client is replaced by a fake that returns scripted replies.
Run: python -m unittest discover -s tests -v
"""

import sys
import types
import unittest
from types import SimpleNamespace
from unittest import mock

# Stub cognee before backend.memory is imported, so nothing real is loaded
sys.modules.setdefault("cognee", types.ModuleType("cognee"))

from backend import judge  # noqa: E402

MEMORY = (
    "PAST INCIDENTS:\nINC-2041: unbounded retry with no backoff.\n\n"
    "CODING STANDARDS:\nRULE-7: retries need a cap and exponential backoff."
)


class FakeClient:
    """Mimics client.chat.completions.create and returns scripted replies in order."""

    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls += 1
        content = self.replies.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


class EnforceRulesTests(unittest.TestCase):
    def test_citation_not_in_memory_is_dropped(self):
        data = {"risk": "medium", "reason": "r", "citations": ["INC-2041", "INC-9999"], "suggestion": "s"}
        out = judge._enforce_rules(data, MEMORY)
        self.assertEqual(out["citations"], ["INC-2041"])

    def test_high_without_valid_citation_is_downgraded(self):
        data = {"risk": "high", "reason": "bad", "citations": ["INC-9999"], "suggestion": "s"}
        out = judge._enforce_rules(data, MEMORY)
        self.assertEqual(out["risk"], "medium")
        self.assertEqual(out["citations"], [])
        self.assertIn("downgraded", out["reason"])

    def test_high_with_valid_citation_stays_high(self):
        data = {"risk": "high", "reason": "bad", "citations": ["RULE-7"], "suggestion": "s"}
        out = judge._enforce_rules(data, MEMORY)
        self.assertEqual(out["risk"], "high")
        self.assertEqual(out["citations"], ["RULE-7"])

    def test_invalid_risk_value_becomes_medium(self):
        for bad in ("critical", "", None, 5):
            with self.subTest(risk=bad):
                data = {"risk": bad, "reason": "r", "citations": [], "suggestion": "s"}
                out = judge._enforce_rules(data, MEMORY)
                self.assertEqual(out["risk"], "medium")
                self.assertIn("invalid risk", out["reason"])

    def test_malformed_citations_field_is_handled(self):
        data = {"risk": "low", "reason": "r", "citations": "INC-2041", "suggestion": "s"}
        out = judge._enforce_rules(data, MEMORY)
        self.assertEqual(out["citations"], [])

    def test_no_memory_mode_skips_citation_rules(self):
        data = {"risk": "high", "reason": "r", "citations": ["INC-2041"], "suggestion": "s"}
        out = judge._enforce_rules(data, "", apply_citation_rules=False)
        self.assertEqual(out["risk"], "high")
        self.assertEqual(out["citations"], [])


class ParseJsonTests(unittest.TestCase):
    def test_code_fences_are_stripped(self):
        raw = '```json\n{"risk": "low", "reason": "ok", "citations": [], "suggestion": "none"}\n```'
        self.assertEqual(judge._parse_json(raw)["risk"], "low")

    def test_plain_fence_without_language_is_stripped(self):
        self.assertEqual(judge._parse_json('```\n{"risk": "low"}\n```')["risk"], "low")

    def test_think_block_and_extra_text_are_tolerated(self):
        raw = '<think>hmm</think>Here you go: {"risk": "medium"} done'
        self.assertEqual(judge._parse_json(raw)["risk"], "medium")

    def test_non_json_raises(self):
        with self.assertRaises(ValueError):
            judge._parse_json("no json here")


class RetryTests(unittest.TestCase):
    def test_invalid_json_triggers_one_retry_then_parses(self):
        fake = FakeClient(["this is not json", '{"risk": "low", "reason": "ok", "citations": [], "suggestion": "s"}'])
        with mock.patch.object(judge, "_client", return_value=fake):
            data = judge._ask_llm("diff", MEMORY)
        self.assertEqual(fake.calls, 2)
        self.assertEqual(data["risk"], "low")

    def test_two_invalid_replies_raise_after_exactly_two_calls(self):
        fake = FakeClient(["nope", "still nope"])
        with mock.patch.object(judge, "_client", return_value=fake):
            with self.assertRaises(ValueError):
                judge._ask_llm("diff", MEMORY)
        self.assertEqual(fake.calls, 2)


class ReviewDiffTests(unittest.TestCase):
    def test_end_to_end_with_fake_memory_and_fake_llm(self):
        reply = '{"risk": "high", "reason": "loop", "citations": ["INC-2041", "INC-0000"], "suggestion": "cap it"}'
        fake = FakeClient([reply])
        with mock.patch.object(judge, "_build_memory_context", return_value=MEMORY), \
             mock.patch.object(judge, "_client", return_value=fake):
            out = judge.review_diff("some diff")
        self.assertEqual(out["risk"], "high")
        self.assertEqual(out["citations"], ["INC-2041"])
        self.assertEqual(out["memory_context"], MEMORY)

    def test_use_memory_false_never_recalls(self):
        reply = '{"risk": "low", "reason": "r", "citations": ["INC-2041"], "suggestion": "s"}'
        fake = FakeClient([reply])
        with mock.patch.object(judge, "_build_memory_context", side_effect=AssertionError("recall called")), \
             mock.patch.object(judge, "_client", return_value=fake):
            out = judge.review_diff("some diff", use_memory=False)
        self.assertEqual(out["citations"], [])
        self.assertEqual(out["memory_context"], "")


if __name__ == "__main__":
    unittest.main()
