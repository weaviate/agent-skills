"""Offline tests for explore_collection.py tenant handling.

Run:  uv run --with weaviate-client==4.23.1 --with typer==0.21.0 --with pytest \
          pytest tests/ -q
No Weaviate database is required.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "skills" / "weaviate" / "scripts")
)

import explore_collection as ex  # noqa: E402


class FakeTenants:
    def __init__(self, names):
        self.names = names

    def get(self):
        return {n: object() for n in self.names}

    def exists(self, name):
        return name in self.names


class FakeCollection:
    def __init__(self, tenants):
        self.tenants = FakeTenants(tenants)
        self.scoped_to = None

    def with_tenant(self, name):
        self.scoped_to = name
        return self


class FakeClient:
    def __init__(self, collection):
        self.collections = SimpleNamespace(use=lambda name: collection)


def config(enabled):
    return SimpleNamespace(multi_tenancy_config=SimpleNamespace(enabled=enabled))


def test_plain_collection_without_tenant_is_returned_as_is():
    col = FakeCollection([])
    got = ex.resolve_collection(FakeClient(col), "Docs", config(False), None)
    assert got is col and col.scoped_to is None


def test_plain_collection_with_tenant_is_rejected():
    col = FakeCollection([])
    with pytest.raises(ValueError, match="does not have multi-tenancy"):
        ex.resolve_collection(FakeClient(col), "Docs", config(False), "acme")


def test_multi_tenant_without_tenant_lists_existing_ones():
    col = FakeCollection(["beta", "acme"])
    with pytest.raises(ValueError, match="Pass --tenant NAME.*acme, beta"):
        ex.resolve_collection(FakeClient(col), "Docs", config(True), None)


def test_multi_tenant_unknown_tenant_is_rejected():
    col = FakeCollection(["acme"])
    with pytest.raises(ValueError, match="Tenant 'nope' not found"):
        ex.resolve_collection(FakeClient(col), "Docs", config(True), "nope")


def test_multi_tenant_known_tenant_scopes_the_collection():
    col = FakeCollection(["acme"])
    got = ex.resolve_collection(FakeClient(col), "Docs", config(True), "acme")
    assert got is col and col.scoped_to == "acme"


def test_many_tenants_are_truncated_in_the_message():
    col = FakeCollection([f"t{i:02d}" for i in range(14)])
    with pytest.raises(ValueError, match=r"\(\+4 more\)"):
        ex.resolve_collection(FakeClient(col), "Docs", config(True), None)
