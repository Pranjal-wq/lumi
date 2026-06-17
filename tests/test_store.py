import pytest

from conftest import FakeEmbedder
from lumi import store
from lumi.ingest import ingest_source
from lumi.migrate import migrate
from lumi.search import search


def test_fresh_qdrant_gets_v1_behind_the_alias(qdrant):
    assert store.ensure_collection(qdrant, "lumi_chunks", 768) == "lumi_chunks_v1"
    assert store.live_collection(qdrant, "lumi_chunks") == "lumi_chunks_v1"
    assert store.vector_size(qdrant, "lumi_chunks_v1") == 768


def test_a_model_with_another_size_is_refused(qdrant):
    store.ensure_collection(qdrant, "lumi_chunks", 768)
    with pytest.raises(store.DimensionMismatch, match="lumi.migrate"):
        store.ensure_collection(qdrant, "lumi_chunks", 1024)


def test_migrate_builds_v2_and_keeps_v1(settings, qdrant, embedder):
    store.ensure_collection(qdrant, settings.collection_alias, embedder.dimension)
    ingest_source("handbook", settings, qdrant, embedder)
    bigger = FakeEmbedder(dim=1024)
    assert migrate(settings, qdrant, bigger) == "lumi_chunks_v2"
    assert store.live_collection(qdrant, "lumi_chunks") == "lumi_chunks_v2"
    assert store.vector_size(qdrant, "lumi_chunks_v2") == 1024
    assert qdrant.count("lumi_chunks_v1").count == 3  # kept for rollback
    assert search("parental leave", settings, qdrant, bigger)[0]["title"] == "Parental leave"
