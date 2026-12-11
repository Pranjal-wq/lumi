import pytest
from conftest import FakeEmbedder

from lumi.embeddings import TessellateEmbedder
from lumi.ingest import ingest_source
from lumi.migrate import migrate
from lumi.search import search


def test_fresh_qdrant_gets_v1_behind_the_alias(store):
    assert store.live() == "lumi_chunks_v1"
    assert store.ensure(768) == "lumi_chunks_v1"


def test_migrate_builds_v2_and_keeps_v1(settings, store, embedder):
    ingest_source("handbook", settings, store, embedder)
    assert migrate(settings, store, embedder) == "lumi_chunks_v2"
    assert store.live() == "lumi_chunks_v2"
    assert store.count("lumi_chunks_v1") == 3  # kept for rollback
    assert search("parental leave", settings, store, embedder)[0]["title"] == "Parental leave"


def test_other_vector_size_is_refused_until_migrated(settings, store, embedder):
    """HELP-12 / SRE-961: a 1024-d model must not run against the 768-d collection."""
    ingest_source("handbook", settings, store, embedder)
    new = FakeEmbedder(TessellateEmbedder("bge-m3", "", "").dimension)
    with pytest.raises(RuntimeError, match="lumi.migrate"):
        store.ensure(new.dimension)
    migrate(settings, store, new)
    assert store.ensure(new.dimension) == "lumi_chunks_v2"
    assert search("parental leave", settings, store, new)[0]["title"] == "Parental leave"
