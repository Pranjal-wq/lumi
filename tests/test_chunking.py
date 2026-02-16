from lumi.chunking import chunk, sections, split
from lumi.sources import parse


def test_header_and_title():
    doc = parse("handbook", "handbook/vpn.md", "---\ntitle: VPN access\nurl: https://wiki/x\n---\n# VPN\n\nAsk IT.\n")
    assert (doc.title, doc.url, doc.text) == ("VPN access", "https://wiki/x", "# VPN\n\nAsk IT.")


def test_one_chunk_per_section():
    doc = parse("handbook", "handbook/a.md", "Intro.\n\n# One\n\nFirst.\n\n## Two\n\nSecond.\n")
    assert [(c.heading, c.text) for c in chunk(doc)] == [("", "Intro."), ("One", "First."), ("Two", "Second.")]


def test_long_sections_are_split():
    body = "\n\n".join(["word " * 100] * 10)
    pieces = split(body, 1500)
    assert len(pieces) > 1 and all(len(p) <= 1500 for p in pieces)


def test_ids_are_stable():
    doc = parse("handbook", "handbook/a.md", "# One\n\nFirst.\n")
    assert chunk(doc)[0].id == chunk(doc)[0].id


def test_text_before_first_heading():
    assert sections("No headings here.") == [("", "No headings here.")]
