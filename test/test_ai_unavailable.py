"""Run from project root: python -m pytest test/test_ai_unavailable.py"""

import asyncio
import os

import pytest

for name in ("DATABASE_URL", "GEMINI_API_KEY", "VOYAGE_API_KEY"):
    os.environ.setdefault(name, "test")

from backend.services import pipeline


@pytest.mark.parametrize("summary, code", [(None, None), (None, [1.0]), ([1.0], None)])
def test_repo_is_not_ready_when_an_ai_service_is_down(monkeypatch, summary, code):
    statuses = []

    async def no_vectors(chunks):
        return [{**chunk, "summary_vector": summary, "code_vector": code} for chunk in chunks]

    monkeypatch.setattr(pipeline, "set_repo_status", lambda _, status, *a, **k: statuses.append(status))
    monkeypatch.setattr(pipeline, "clone_repo", lambda url: "clone")
    monkeypatch.setattr(pipeline, "walk_files", lambda path: ["file"])
    monkeypatch.setattr(pipeline, "chunk_files", lambda files: [{"file_path": "a.py"}])
    monkeypatch.setattr(pipeline, "process_chunks", no_vectors)
    for name in ("set_repo_phase", "update_repo_chunk_count", "cleanup_repo"):
        monkeypatch.setattr(pipeline, name, lambda *a: None)
    monkeypatch.setattr(pipeline, "insert_chunks_batch", lambda *a: pytest.fail("saved an empty analysis"))

    asyncio.run(pipeline.run_pipeline("repo", "https://github.com/a/b"))

    assert statuses == ["ingesting", "failed"]
