"""Split a document into chunks small enough to embed well: one per section, long sections by paragraph."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass

from lumi.sources import Doc

MAX_CHARS = 1500
HEADING = re.compile(r"^(#{1,3})\s+(.*)$", re.M)


@dataclass(frozen=True)
class Chunk:
    doc: Doc
    n: int
    heading: str
    text: str

    @property
    def id(self) -> str:
        """Stable per document and position, so a re-index overwrites the same points."""
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{self.doc.doc_id}#{self.n}"))

    def payload(self) -> dict:
        return {"doc_id": self.doc.doc_id, "source": self.doc.source, "title": self.doc.title,
                "url": self.doc.url, "heading": self.heading, "text": self.text, "hash": self.doc.hash}


def sections(text: str) -> list[tuple[str, str]]:
    """(heading, body) pairs; text before the first heading gets an empty heading."""
    marks = list(HEADING.finditer(text))
    out = [("", text[: marks[0].start()] if marks else text)]
    for m, nxt in zip(marks, marks[1:] + [None]):
        out.append((m.group(2).strip(), text[m.end() : nxt.start() if nxt else len(text)]))
    return [(h, b.strip()) for h, b in out if b.strip()]


def split(body: str, max_chars: int) -> list[str]:
    """Paragraphs packed into pieces of at most max_chars (a longer paragraph is cut hard)."""
    pieces, cur = [], ""
    for para in (p.strip() for p in body.split("\n\n")):
        while len(para) > max_chars:
            pieces += [cur] if cur else []
            pieces.append(para[:max_chars])
            cur, para = "", para[max_chars:]
        if cur and len(cur) + 2 + len(para) > max_chars:
            pieces.append(cur)
            cur = para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    return [p for p in pieces + [cur] if p]


def chunk(doc: Doc, max_chars: int = MAX_CHARS) -> list[Chunk]:
    out: list[Chunk] = []
    for heading, body in sections(doc.text):
        for piece in split(body, max_chars):
            out.append(Chunk(doc, len(out), heading, piece))
    return out
