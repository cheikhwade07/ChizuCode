"""
test_limits.py - usage limit rules, without a database, network or API keys.

Run from project root:
    python -m pytest test/test_limits.py
"""

import os
from types import SimpleNamespace

os.environ.setdefault("DATABASE_URL", "postgresql://unused")

import pytest
from fastapi import HTTPException

from backend.services import examples, limits


def _request(headers=None):
    return SimpleNamespace(headers=headers or {}, client=SimpleNamespace(host="10.0.0.1"))


def test_no_limits_in_development(monkeypatch):
    monkeypatch.setattr(limits, "LIMITS_ENABLED", False)
    monkeypatch.setattr(limits, "consume_usage", lambda *a: pytest.fail("limit was checked"))
    limits.check_question("x" * 10_000)
    limits.spend_question(_request())
    limits.spend_ingest(_request())


@pytest.mark.parametrize("blocked_by", ["visitor", "site"])
def test_live_question_limits_return_429(monkeypatch, blocked_by):
    monkeypatch.setattr(limits, "LIMITS_ENABLED", True)
    monkeypatch.setattr(limits, "consume_usage", lambda *a: blocked_by)
    with pytest.raises(HTTPException) as error:
        limits.spend_question(_request())
    assert error.value.status_code == 429


def test_live_question_length(monkeypatch):
    monkeypatch.setattr(limits, "LIMITS_ENABLED", True)
    limits.check_question("x" * 500)
    with pytest.raises(HTTPException):
        limits.check_question("x" * 501)


def test_visitor_cannot_choose_their_ip():
    headers = {"x-forwarded-for": "127.0.0.1", "do-connecting-ip": "203.0.113.7"}
    assert limits.client_ip(_request(headers)) == "203.0.113.7"
    assert limits.client_ip(_request({"x-forwarded-for": "127.0.0.1"})) == "10.0.0.1"


def test_only_good_example_answers_are_saved():
    url, questions = next(iter(examples.EXAMPLE_REPOS.items()))
    question = questions[0]
    repo = {"id": "1", "github_url": f"{url}.git", "updated_at": "a"}
    good = {"answer": "yes", "confidence": "high", "sources": [{}]}

    examples.save_answer(repo, "query", question, {**good, "confidence": "low"})
    assert examples.get_saved_answer(repo, "query", question) is None
    examples.save_answer({**repo, "github_url": "other"}, "query", question, good)
    assert examples.get_saved_answer({**repo, "github_url": "other"}, "query", question) is None

    examples.save_answer(repo, "query", question, good)
    assert examples.get_saved_answer(repo, "query", question) == good
    assert examples.get_saved_answer(repo, "workflow", question) is None
    assert examples.get_saved_answer({**repo, "updated_at": "b"}, "query", question) is None
