"""Process-wide settings and clients, built on first use."""

from __future__ import annotations

from functools import cache

from lumi import store
from lumi.config import Settings
from lumi.embeddings import get_embedder


@cache
def settings() -> Settings:
    return Settings.from_env()


@cache
def qdrant():
    return store.client(settings())


@cache
def embedder():
    return get_embedder(settings())
