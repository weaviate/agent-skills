"""Offline tests for skills/weaviate/scripts/create_collection.py name handling.

Run:  uv run --with weaviate-client==4.23.1 --with typer==0.21.0 --with pytest \
          pytest tests/ -q
No Weaviate database is required.
"""

import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "skills" / "weaviate" / "scripts")
)

import create_collection as cc  # noqa: E402


@pytest.mark.parametrize(
    "given, expected",
    [
        ("articleChunks", "ArticleChunks"),
        ("productReviews", "ProductReviews"),
        ("myDB", "MyDB"),
        ("faq", "Faq"),
        ("Already", "Already"),
        ("x", "X"),
    ],
)
def test_capitalize_first_keeps_the_rest(given, expected):
    assert cc.capitalize_first(given) == expected


class _FakeCollections:
    def __init__(self):
        self.created = None

    def exists(self, name):
        self.created = name
        raise RuntimeError("stop here, name already checked")


class _FakeClient:
    def __init__(self):
        self.collections = _FakeCollections()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_cli_passes_camel_case_name_through(monkeypatch):
    client = _FakeClient()
    monkeypatch.setattr(cc, "get_client", lambda: client)
    result = CliRunner().invoke(
        cc.app,
        ["articleChunks", "-p", '[{"name": "title", "data_type": "text"}]'],
    )
    assert client.collections.created == "ArticleChunks"
    assert result.exit_code == 1  # our fake raises on purpose


@pytest.mark.parametrize("bad", ["", "   "])
def test_cli_rejects_empty_name(bad, monkeypatch):
    monkeypatch.setattr(cc, "get_client", lambda: pytest.fail("should not connect"))
    result = CliRunner().invoke(
        cc.app, [bad, "-p", '[{"name": "title", "data_type": "text"}]']
    )
    assert result.exit_code == 1
    assert "cannot be empty" in result.output
