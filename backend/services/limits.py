"""
limits.py - usage limits for the live site.

Limits are off unless USAGE_LIMITS=on. The Dockerfile sets it, so the deployed
backend is limited and a local `uvicorn backend.main:app --reload` is not.
"""

from __future__ import annotations

import os

from fastapi import HTTPException, Request

from backend.db.database import consume_usage

LIMITS_ENABLED = os.getenv("USAGE_LIMITS", "off").strip().lower() == "on"

VISITOR_DAILY_INGESTS = 3
SITE_DAILY_INGESTS = int(os.getenv("SITE_DAILY_INGESTS", "20"))
VISITOR_DAILY_QUESTIONS = int(os.getenv("VISITOR_DAILY_QUESTIONS", "30"))
SITE_DAILY_QUESTIONS = int(os.getenv("SITE_DAILY_QUESTIONS", "500"))
MAX_QUESTION_CHARS = 500
MAX_CONTEXT_CHUNKS = 10
MAX_ANSWER_TOKENS = 2048 if LIMITS_ENABLED else None


def client_ip(request: Request) -> str:
    """
    DigitalOcean puts the visitor's address in do-connecting-ip. X-Forwarded-For
    is not used because a visitor can send their own value.
    """
    header_ip = request.headers.get("do-connecting-ip", "").strip()
    if header_ip:
        return header_ip
    return request.client.host if request.client else "unknown"


def check_question(question: str) -> None:
    if LIMITS_ENABLED and len(question) > MAX_QUESTION_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"Please keep questions under {MAX_QUESTION_CHARS} characters.",
        )


def spend_question(request: Request) -> None:
    """Count one question or workflow, or raise 429 when a daily limit is reached."""
    if not LIMITS_ENABLED:
        return
    blocked_by = consume_usage(
        "question", client_ip(request), SITE_DAILY_QUESTIONS, VISITOR_DAILY_QUESTIONS
    )
    if blocked_by == "visitor":
        raise _limit_error(
            f"You have reached the limit of {VISITOR_DAILY_QUESTIONS} questions per day. "
            "Try again tomorrow."
        )
    if blocked_by == "site":
        raise _limit_error("ChizuCode has reached its question limit for today. Try again tomorrow.")


def spend_ingest(request: Request) -> None:
    """Count one repo analysis toward the site limit, including retries."""
    if not LIMITS_ENABLED:
        return
    if consume_usage("ingest", client_ip(request), SITE_DAILY_INGESTS):
        raise _limit_error(
            "ChizuCode has reached its limit for new repositories today. "
            "Repositories that are already analyzed still work."
        )


def _limit_error(message: str) -> HTTPException:
    return HTTPException(status_code=429, detail={"error": "rate_limited", "message": message})
