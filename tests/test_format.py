from lumi.search import format_answer, snippet


def test_links_and_headings():
    text = format_answer([{"title": "VPN access", "heading": "Request", "url": "https://wiki/vpn", "text": "Use the portal."}])
    assert "*<https://wiki/vpn|VPN access > Request>*" in text and "> Use the portal." in text


def test_snippet_cuts_at_a_word():
    assert snippet("one two three", limit=9) == "one two…"
