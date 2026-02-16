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


def replace_source(qdrant: QdrantClient, source: str, points: list[models.PointStruct], batch_size: int) -> None:
    qdrant.delete(COLLECTION, points_selector=models.FilterSelector(filter=models.Filter(must=[
        models.FieldCondition(key="source", match=models.MatchValue(value=source))])))
    for i in range(0, len(points), batch_size):
        qdrant.upsert(COLLECTION, points=points[i : i + batch_size], wait=True)


def search(qdrant: QdrantClient, vector: list[float], top_k: int, min_score: float) -> list[models.ScoredPoint]:
    return qdrant.query_points(COLLECTION, query=vector, limit=top_k, score_threshold=min_score,
                               with_payload=True).points
