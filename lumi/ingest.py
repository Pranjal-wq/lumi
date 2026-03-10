"""Index one source or all of them: load, chunk, embed, upsert.

    python -m lumi.ingest                    # every source
    python -m lumi.ingest --source runbooks
"""

from __future__ import annotations

import argparse
import logging
import time

from qdrant_client import models

from lumi import chunking, sources, store
from lumi.config import SOURCES, Settings
from lumi.embeddings import Embedder, get_embedder

log = logging.getLogger("lumi.ingest")


def ingest_source(source: str, settings: Settings, qdrant, embedder: Embedder) -> int:
    chunks = [c for doc in sources.load(source, settings.sources_dir) for c in chunking.chunk(doc)]
    vectors = embedder.embed([c.text for c in chunks])
    points = [models.PointStruct(id=c.id, vector=v, payload=c.payload()) for c, v in zip(chunks, vectors)]
    store.replace_source(qdrant, source, points, settings.upsert_batch_size)
    return len(points)


def main() -> None:
    ap = argparse.ArgumentParser(description="Index Lumi's sources into Qdrant.")
    ap.add_argument("--source", choices=SOURCES, help="only this source (default: all)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = Settings.from_env()
    qdrant = store.client(settings)
    store.ensure_collection(qdrant)
    embedder = get_embedder(settings)
    for source in [args.source] if args.source else SOURCES:
        started = time.monotonic()
        n = ingest_source(source, settings, qdrant, embedder)
        log.info("%s: %d chunks in %.0fs", source, n, time.monotonic() - started)


if __name__ == "__main__":
    main()
