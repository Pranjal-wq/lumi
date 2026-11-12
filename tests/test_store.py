from lumi.ingest import ingest_source
from lumi.migrate import migrate
from lumi.search import search


def test_fresh_qdrant_gets_v1_behind_the_alias(store):
    assert store.live() == "lumi_chunks_v1"
    assert store.ensure() == "lumi_chunks_v1"


def test_migrate_builds_v2_and_keeps_v1(settings, store, embedder):
    ingest_source("handbook", settings, store, embedder)
    assert migrate(settings, store, embedder) == "lumi_chunks_v2"
    assert store.live() == "lumi_chunks_v2"
    assert store.count("lumi_chunks_v1") == 3  # kept for rollback
    assert search("parental leave", settings, store, embedder)[0]["title"] == "Parental leave"
