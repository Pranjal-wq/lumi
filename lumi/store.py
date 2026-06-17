"""The Qdrant side.

Lumi reads and writes through an alias (COLLECTION_ALIAS, `lumi_chunks`) that points at a versioned collection
(`lumi_chunks_v1`, `lumi_chunks_v2`, ...). A collection's vector size is fixed when it is created and must match
the embedding model, so a model with another size needs a new collection: `python -m lumi.migrate` builds the next
version and moves the alias once it is complete. Never drop or recreate the collection the alias points at
(SRE-961: Lumi answered nothing for 52 minutes).
"""

from __future__ import annotations

import re

from qdrant_client import QdrantClient, models

from lumi.config import Settings


class DimensionMismatch(RuntimeError):
    pass


def client(settings: Settings) -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)


def live_collection(qdrant: QdrantClient, alias: str) -> str | None:
    """The collection `alias` points at, or None."""
    return next((a.collection_name for a in qdrant.get_aliases().aliases if a.alias_name == alias), None)


def vector_size(qdrant: QdrantClient, name: str) -> int:
    return qdrant.get_collection(name).config.params.vectors.size


def next_collection(qdrant: QdrantClient, alias: str) -> str:
    pattern = re.compile(rf"{re.escape(alias)}_v(\d+)")
    versions = [int(m.group(1)) for c in qdrant.get_collections().collections if (m := pattern.fullmatch(c.name))]
    return f"{alias}_v{max(versions, default=0) + 1}"


def create_collection(qdrant: QdrantClient, name: str, dim: int) -> None:
    qdrant.create_collection(name, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))
    for field in ("source", "doc_id"):
        qdrant.create_payload_index(name, field, models.PayloadSchemaType.KEYWORD)


def point_alias(qdrant: QdrantClient, alias: str, name: str) -> None:
    """Point `alias` at `name` in one atomic step. The collection it pointed at before is left as it is."""
    ops: list = [models.CreateAliasOperation(create_alias=models.CreateAlias(collection_name=name, alias_name=alias))]
    if live_collection(qdrant, alias):
        ops.insert(0, models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name=alias)))
    qdrant.update_collection_aliases(change_aliases_operations=ops)


def ensure_collection(qdrant: QdrantClient, alias: str, dim: int) -> str:
    """The collection the alias points at, checked against the model's vector size. On an empty Qdrant, creates
    `<alias>_v1` and the alias."""
    live = live_collection(qdrant, alias)
    if live is None:
        live = next_collection(qdrant, alias)
        create_collection(qdrant, live, dim)
        point_alias(qdrant, alias, live)
        return live
    size = vector_size(qdrant, live)
    if size != dim:
        raise DimensionMismatch(
            f"{alias} -> {live} holds {size}-d vectors but EMBEDDING_MODEL gives {dim}-d vectors. Do not drop {live}: "
            f"run `python -m lumi.migrate` to build a {dim}-d collection and move the alias (SRE wiki: "
            f"'Re-embedding / changing the embedding model').")
    return live


def _match(key: str, values: list[str]) -> models.Filter:
    return models.Filter(must=[models.FieldCondition(key=key, match=models.MatchAny(any=values))])


def hashes(qdrant: QdrantClient, collection: str, source: str) -> dict[str, str]:
    """doc_id -> content hash of every document of `source` in the collection."""
    out: dict[str, str] = {}
    offset = None
    while True:
        points, offset = qdrant.scroll(collection, scroll_filter=_match("source", [source]), limit=1000,
                                       offset=offset, with_payload=["doc_id", "hash"], with_vectors=False)
        out.update((p.payload["doc_id"], p.payload.get("hash", "")) for p in points)
        if offset is None:
            return out


def delete_docs(qdrant: QdrantClient, collection: str, doc_ids: list[str]) -> None:
    if doc_ids:
        qdrant.delete(collection, points_selector=models.FilterSelector(filter=_match("doc_id", doc_ids)), wait=True)


def upsert(qdrant: QdrantClient, collection: str, points: list[models.PointStruct], batch_size: int) -> None:
    for i in range(0, len(points), batch_size):
        qdrant.upsert(collection, points=points[i : i + batch_size], wait=True)


def search(qdrant: QdrantClient, collection: str, vector: list[float], top_k: int,
           min_score: float) -> list[models.ScoredPoint]:
    return qdrant.query_points(collection, query=vector, limit=top_k, score_threshold=min_score,
                               with_payload=True).points
