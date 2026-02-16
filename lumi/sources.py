"""Documents Lumi answers from: Markdown files under SOURCES_DIR/<source>/.

The nightly wiki export writes each page as Markdown with a small header:

    ---
    title: Parental leave
    url: https://wiki.lumenfold.example.com/display/HR/Parental+leave
    ---
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Doc:
    source: str
    doc_id: str  # "<source>/<path relative to the source folder>"
    title: str
    url: str
    text: str

    @property
    def hash(self) -> str:
        return hashlib.sha256(f"{self.title}\n{self.url}\n{self.text}".encode()).hexdigest()


def parse(source: str, doc_id: str, raw: str) -> Doc:
    meta: dict[str, str] = {}
    body = raw
    if raw.startswith("---\n"):
        header, _, body = raw[4:].partition("\n---\n")
        for line in header.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    title = meta.get("title") or Path(doc_id).stem.replace("-", " ").capitalize()
    return Doc(source, doc_id, title, meta.get("url", ""), body.strip())


def load(source: str, root: Path) -> list[Doc]:
    folder = root / source
    return [parse(source, f"{source}/{p.relative_to(folder).as_posix()}", p.read_text(encoding="utf-8"))
            for p in sorted(folder.rglob("*.md"))]
