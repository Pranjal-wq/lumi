import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient

from lumi import deps
from lumi.app import app
from lumi.config import Settings
from lumi.slack import verify


def sign(secret: str, ts: str, body: bytes) -> str:
    return "v0=" + hmac.new(secret.encode(), f"v0:{ts}:".encode() + body, hashlib.sha256).hexdigest()


def test_verify():
    ts = str(int(time.time()))
    assert verify("s3cret", ts, b"{}", sign("s3cret", ts, b"{}"))
    assert not verify("s3cret", ts, b"{}", sign("other", ts, b"{}"))
    assert not verify("s3cret", str(int(time.time()) - 600), b"{}", sign("s3cret", str(int(time.time()) - 600), b"{}"))


def test_url_verification(monkeypatch):
    monkeypatch.setattr(deps, "settings", lambda: Settings(slack_signing_secret="s3cret"))
    body = json.dumps({"type": "url_verification", "challenge": "abc"}).encode()
    ts = str(int(time.time()))
    r = TestClient(app).post("/slack/events", content=body,
                             headers={"X-Slack-Request-Timestamp": ts, "X-Slack-Signature": sign("s3cret", ts, body)})
    assert r.json() == {"challenge": "abc"}


def test_bad_signature_is_refused(monkeypatch):
    monkeypatch.setattr(deps, "settings", lambda: Settings(slack_signing_secret="s3cret"))
    r = TestClient(app).post("/slack/events", content=b"{}", headers={"X-Slack-Request-Timestamp": "1",
                                                                       "X-Slack-Signature": "v0=x"})
    assert r.status_code == 401
