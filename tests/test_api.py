from fastapi.testclient import TestClient

from lumi import deps, store
from lumi.app import app
from lumi.ingest import ingest_source


def test_ask(monkeypatch, settings, qdrant, embedder):
    store.ensure_collection(qdrant, settings.collection_alias, embedder.dimension)
    ingest_source("handbook", settings, qdrant, embedder)
    monkeypatch.setattr(deps, "settings", lambda: settings)
    monkeypatch.setattr(deps, "qdrant", lambda: qdrant)
    monkeypatch.setattr(deps, "embedder", lambda: embedder)
    r = TestClient(app).post("/api/ask", json={"question": "how do I get VPN access"})
    assert r.status_code == 200
    assert r.json()["sources"][0]["url"] == "https://wiki.lumenfold.example.com/display/IT/VPN"


def test_question_too_short():
    assert TestClient(app).post("/api/ask", json={"question": "?"}).status_code == 422
