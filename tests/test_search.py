from lumi import store
from lumi.ingest import ingest_source
from lumi.search import format_answer, search


def test_ingest_then_search(settings, qdrant, embedder):
    store.ensure_collection(qdrant, settings.collection_alias, embedder.dimension)
    assert ingest_source("handbook", settings, qdrant, embedder) == 3
    hits = search("how much paid parental leave do I get", settings, qdrant, embedder)
    assert hits[0]["title"] == "Parental leave"
    assert "Parental leave" in format_answer(hits)


def test_unchanged_docs_are_skipped(settings, qdrant, embedder):
    store.ensure_collection(qdrant, settings.collection_alias, embedder.dimension)
    ingest_source("handbook", settings, qdrant, embedder)
    assert ingest_source("handbook", settings, qdrant, embedder) == 0
    assert ingest_source("handbook", settings, qdrant, embedder, full=True) == 3


def test_changed_and_removed_docs(settings, qdrant, embedder):
    store.ensure_collection(qdrant, settings.collection_alias, embedder.dimension)
    ingest_source("handbook", settings, qdrant, embedder)
    hb = settings.sources_dir / "handbook"
    (hb / "vpn.md").unlink()
    (hb / "parental-leave.md").write_text("---\ntitle: Parental leave\n---\nEvery parent gets 26 weeks.\n")
    assert ingest_source("handbook", settings, qdrant, embedder) == 1
    assert qdrant.count(settings.collection_alias).count == 1
