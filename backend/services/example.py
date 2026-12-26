"""
example.py - the example repo opened by the "Try an example" button.

Answers to the starter questions are kept in memory, so each one is generated
once per analysis and then costs nothing. They reset when the backend restarts.
"""

from __future__ import annotations

import os

EXAMPLE_REPO_URL = os.getenv("EXAMPLE_REPO_URL", "https://github.com/cheikhwade07/ChizuCode")

STARTER_QUESTIONS = [
    "How does ChizuCode answer a question about a repo?",
    "What happens after I submit a GitHub link?",
    "How are files grouped into domains?",
]

_answers: dict[tuple[str, str, str, str], dict] = {}


def _key(repo: dict, mode: str, question: str) -> tuple[str, str, str, str] | None:
    if repo.get("github_url") != EXAMPLE_REPO_URL or question not in STARTER_QUESTIONS:
        return None
    return str(repo["id"]), str(repo.get("updated_at")), mode, question


def get_saved_answer(repo: dict, mode: str, question: str) -> dict | None:
    key = _key(repo, mode, question)
    return _answers.get(key) if key else None


def save_answer(repo: dict, mode: str, question: str, result: dict) -> None:
    key = _key(repo, mode, question)
    # Failed answers come back with low confidence. Do not keep those.
    if key and result.get("sources") and result.get("confidence") != "low":
        _answers[key] = result
