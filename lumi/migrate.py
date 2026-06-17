"""Move Lumi to another embedding model without downtime (SRE-961).

    EMBEDDING_MODEL=<new model> python -m lumi.migrate

Builds the next collection (`lumi_chunks_v2` after `lumi_chunks_v1`) with the new model's vector size, re-embeds
every source into it and checks the point count, then points the alias at it in one atomic step. Lumi keeps
answering from the old collection until the swap. The old collection stays for rollback (point the alias back);
delete it by hand after 7 days. Deploy the API with the new EMBEDDING_MODEL right after the swap: until then its
questions are embedded with the old model.
"""

from __future__ import annotations

import logging

from lumi import store
from lumi.config import SOURCES, Settings
from lumi.embeddings import Embedder, get_embedder
from lumi.ingest import ingest_source

log = logging.getLogger("lumi.migrate")


def migrate(settings: Settings, qdrant, embedder: Embedder) -> str:
    alias = settings.collection_alias
    old = store.live_collection(qdrant, alias)
    new = store.next_collection(qdrant, alias)
    store.create_collection(qdrant, new, embedder.dimension)
    log.info("%s: building %s (%s, %d-d); the alias stays on %s until it is complete",
             alias, new, embedder.model, embedder.dimension, old)
    total = sum(ingest_source(s, settings, qdrant, embedder, full=True, collection=new) for s in SOURCES)
    count = qdrant.count(new, exact=True).count
    if count != total:
        raise SystemExit(f"{new} has {count} points, expected {total}: the alias is still on {old}")
    store.point_alias(qdrant, alias, new)
    log.info("%s: %s -> %s (%d points). Keep %s for 7 days for rollback.", alias, old, new, count, old)
    return new


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = Settings.from_env()
    migrate(settings, store.client(settings), get_embedder(settings))


if __name__ == "__main__":
    main()
