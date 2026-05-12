"""The Qdrant side: one collection of chunks, searched by cosine similarity."""

from __future__ import annotations

from qdrant_client import QdrantClient, models

from lumi.config import Settings

COLLECTION = "lumi_docs"
VECTOR_SIZE = 768  # bge-base-en-v1.5


def client(settings: Settings) -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)


def ensure_collection(qdrant: QdrantClient) -> None:
    if not qdrant.collection_exists(COLLECTION):
        qdrant.create_collection(COLLECTION, vectors_config=models.VectorParams(
            size=VECTOR_SIZE, distance=models.Distance.COSINE))
        for field in ("source", "doc_id"):
            qdrant.create_payload_index(COLLECTION, field, models.PayloadSchemaType.KEYWORD)


def _match(key: str, values: list[str]) -> models.Filter:
    return models.Filter(must=[models.FieldCondition(key=key, match=models.MatchAny(any=values))])


def hashes(qdrant: QdrantClient, source: str) -> dict[str, str]:
    """doc_id -> content hash of every document of `source` in the index."""
    out: dict[str, str] = {}
    offset = None
    while True:
        points, offset = qdrant.scroll(COLLECTION, scroll_filter=_match("source", [source]), limit=1000,
                                       offset=offset, with_payload=["doc_id", "hash"], with_vectors=False)
        out.update((p.payload["doc_id"], p.payload.get("hash", "")) for p in points)
        if offset is None:
            return out


def delete_docs(qdrant: QdrantClient, doc_ids: list[str]) -> None:
    if doc_ids:
        qdrant.delete(COLLECTION, points_selector=models.FilterSelector(filter=_match("doc_id", doc_ids)), wait=True)


def upsert(qdrant: QdrantClient, points: list[models.PointStruct], batch_size: int) -> None:
    for i in range(0, len(points), batch_size):
        qdrant.upsert(COLLECTION, points=points[i : i + batch_size], wait=True)


def search(qdrant: QdrantClient, vector: list[float], top_k: int, min_score: float) -> list[models.ScoredPoint]:
    return qdrant.query_points(COLLECTION, query=vector, limit=top_k, score_threshold=min_score,
                               with_payload=True).points
