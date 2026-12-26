"""Run from project root: python -m pytest test/test_cluster_loop.py"""

import asyncio
import os

import pytest

for name in ("DATABASE_URL", "GEMINI_API_KEY", "VOYAGE_API_KEY"):
    os.environ.setdefault(name, "test")

from backend.services import clusterer


def leaf_paths(node):
    if node["type"] == "leaf":
        return [node["file_path"]]
    return [path for child in node["children"] for path in leaf_paths(child)]


@pytest.mark.parametrize("count", [4, 10, 11, 40])
@pytest.mark.parametrize("vector", [[1.0, 0.0], None])
def test_similar_files_in_one_folder_finish(monkeypatch, count, vector):
    async def no_gemini(prompt):
        return {}

    monkeypatch.setattr(clusterer, "_call_gemini", no_gemini)
    paths = [f"app/ui/file{i}.ts" for i in range(count)]
    chunks = [{"file_path": path, "summary": "same", "summary_vector": vector} for path in paths]

    tree = asyncio.run(asyncio.wait_for(clusterer.build_cluster_tree(chunks, "repo"), timeout=3))

    assert sorted(leaf_paths(tree)) == sorted(paths)
