"""Question -> the best matching passages, with links to their pages."""

from __future__ import annotations

from lumi.config import Settings
from lumi.embeddings import Embedder
from lumi.store import Store

NO_MATCH = ("I couldn't find that in the handbook, the runbooks or IT's how-tos. Try other words, or ask a person: "
            "#it-help for laptops and access, #people-team for leave and benefits, #sre-oncall for production.")


def search(question: str, settings: Settings, store: Store, embedder: Embedder) -> list[dict]:
    [vector] = embedder.embed([question])
    return [p.payload | {"score": p.score} for p in store.search(vector, settings.search_top_k, settings.search_min_score)]


def format_answer(hits: list[dict]) -> str:
    if not hits:
        return NO_MATCH
    lines = ["Here's what I found:"]
    for h in hits[:3]:
        title = f"{h['title']} > {h['heading']}" if h["heading"] else h["title"]
        link = f"<{h['url']}|{title}>" if h["url"] else title
        lines.append(f"*{link}*\n> {snippet(h['text'])}")
    return "\n\n".join(lines)


def snippet(text: str, limit: int = 300) -> str:
    """The first `limit` characters, cut at a word boundary, on one quoted line."""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"
