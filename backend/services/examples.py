"""
examples.py - analyzed repos that visitors can open without submitting a link.

Answers to the starter questions are kept in memory, so each one is generated
once per analysis and then costs nothing. They reset when the backend restarts.
"""

from __future__ import annotations

# Shown in this order. A repo is only listed once it has been analyzed.
EXAMPLE_REPOS: dict[str, list[str]] = {
    "https://github.com/cheikhwade07/Soki": [
        "How does Soki generate flashcards from a PDF?",
        "How does Soki decide when to review a card?",
        "How does login work?",
    ],
    "https://github.com/cheikhwade07/ChizuCode": [
        "How does ChizuCode answer a question about a repo?",
        "What happens after I submit a GitHub link?",
        "How are files grouped into domains?",
    ],
    "https://github.com/PHACDataHub/CAN-SR": [
        "How does citation screening work?",
        "How does CAN-SR extract data from a paper?",
        "How are background jobs handled?",
    ],
}

_answers: dict[tuple[str, str, str, str], dict] = {}


def starter_questions(repo: dict) -> list[str]:
    # Older rows were stored with a .git suffix.
    return EXAMPLE_REPOS.get(str(repo.get("github_url")).removesuffix(".git"), [])


def _key(repo: dict, mode: str, question: str) -> tuple[str, str, str, str] | None:
    if question not in starter_questions(repo):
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
