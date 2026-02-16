"""Index the handbook: load, chunk, embed, upsert.

    python -m lumi.ingest
"""

from __future__ import annotations

import logging
import time

from qdrant_client import models

from lumi import chunking, sources, store
from lumi.config import Settings
from lumi.embeddings import Embedder, get_embedder

log = logging.getLogger("lumi.ingest")


def ingest_source(source: str, settings: Settings, qdrant, embedder: Embedder) -> int:
    chunks = [c for doc in sources.load(source, settings.sources_dir) for c in chunking.chunk(doc)]
    vectors = embedder.embed([c.text for c in chunks])
    points = [models.PointStruct(id=c.id, vector=v, payload=c.payload()) for c, v in zip(chunks, vectors)]
    store.replace_source(qdrant, source, points, settings.upsert_batch_size)
    return len(points)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = Settings.from_env()
    qdrant = store.client(settings)
    store.ensure_collection(qdrant)
    started = time.monotonic()
    n = ingest_source("handbook", settings, qdrant, get_embedder(settings))
    log.info("handbook: %d chunks in %.0fs", n, time.monotonic() - started)


if __name__ == "__main__":
    main()
