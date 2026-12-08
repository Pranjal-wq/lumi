from lumi.search import NO_MATCH, format_answer, snippet


def test_links_and_headings():
    text = format_answer([{"title": "VPN access", "heading": "Request", "url": "https://wiki/vpn", "text": "Use the portal."}])
    assert "*<https://wiki/vpn|VPN access > Request>*" in text and "> Use the portal." in text


def test_snippet_cuts_at_a_word():
    assert snippet("one two three", limit=9) == "one two…"


def test_no_match_points_to_people():
    assert format_answer([]) == NO_MATCH and "#it-help" in NO_MATCH
