"""Text -> vectors, through Tessellate's hosted embedding API (OpenAI-compatible /embeddings)."""

from __future__ import annotations

from typing import Protocol

import httpx

from lumi.config import Settings

MAX_INPUTS = 64  # Tessellate takes at most 64 texts per request


class Embedder(Protocol):
    model: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class TessellateEmbedder:
    def __init__(self, model: str, url: str, api_key: str, http: httpx.Client | None = None) -> None:
        self.model = model
        self.http = http or httpx.Client(base_url=url, headers={"Authorization": f"Bearer {api_key}"}, timeout=30)

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), MAX_INPUTS):
            r = self.http.post("/embeddings", json={"model": self.model, "input": texts[i : i + MAX_INPUTS]})
            r.raise_for_status()
            data = sorted(r.json()["data"], key=lambda d: d["index"])
            vectors += [d["embedding"] for d in data]
        return vectors


def get_embedder(settings: Settings) -> Embedder:
    return TessellateEmbedder(settings.embedding_model, settings.embedding_api_url, settings.embedding_api_key)
