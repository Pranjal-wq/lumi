from lumi import store
from lumi.ingest import ingest_source
from lumi.search import format_answer, search


def test_ingest_then_search(settings, qdrant, embedder):
    store.ensure_collection(qdrant)
    assert ingest_source("handbook", settings, qdrant, embedder) == 3
    hits = search("how much paid parental leave do I get", settings, qdrant, embedder)
    assert hits[0]["title"] == "Parental leave"
    assert "Parental leave" in format_answer(hits)


def test_reingest_replaces_the_source(settings, qdrant, embedder):
    store.ensure_collection(qdrant)
    ingest_source("handbook", settings, qdrant, embedder)
    (settings.sources_dir / "handbook" / "vpn.md").unlink()
    assert ingest_source("handbook", settings, qdrant, embedder) == 2
    assert qdrant.count(store.COLLECTION).count == 2
