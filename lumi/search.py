"""Question -> the best matching handbook passages."""

from __future__ import annotations

from lumi import store
from lumi.config import Settings
from lumi.embeddings import Embedder


def search(question: str, settings: Settings, qdrant, embedder: Embedder) -> list[dict]:
    [vector] = embedder.embed([question])
    return [p.payload | {"score": p.score}
            for p in store.search(qdrant, vector, settings.search_top_k, settings.search_min_score)]


def format_answer(hits: list[dict]) -> str:
    if not hits:
        return "Sorry, I couldn't find anything about that."
    lines = ["Here's what I found:"]
    for h in hits[:3]:
        lines.append(f"*{h['title']}*{' > ' + h['heading'] if h['heading'] else ''}\n> {h['text'][:400]}")
    return "\n\n".join(lines)
