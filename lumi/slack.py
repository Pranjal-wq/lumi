"""Slack Events API: answer when someone mentions @lumi or DMs it."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import time

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from lumi import deps
from lumi.search import format_answer, search

router = APIRouter()
MENTION = re.compile(r"<@[A-Z0-9]+>")


def verify(secret: str, timestamp: str, body: bytes, signature: str, now: float | None = None) -> bool:
    """Slack's v0 request signature; requests older than five minutes are refused (replays)."""
    if not timestamp.isdigit() or abs((now or time.time()) - int(timestamp)) > 300:
        return False
    mac = hmac.new(secret.encode(), b"v0:" + timestamp.encode() + b":" + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"v0={mac}", signature)


def answer(channel: str, thread_ts: str, question: str) -> None:
    """Reply in the question's thread, so a busy channel stays readable."""
    settings = deps.settings()
    text = format_answer(search(question, settings, deps.qdrant(), deps.embedder()))
    httpx.post("https://slack.com/api/chat.postMessage",
               json={"channel": channel, "thread_ts": thread_ts, "text": text, "unfurl_links": False},
               headers={"Authorization": f"Bearer {settings.slack_bot_token}"}, timeout=10)


@router.post("/slack/events")
async def events(request: Request, background: BackgroundTasks) -> dict:
    body = await request.body()
    if not verify(deps.settings().slack_signing_secret, request.headers.get("X-Slack-Request-Timestamp", ""),
                  body, request.headers.get("X-Slack-Signature", "")):
        raise HTTPException(401, "bad signature")
    payload = json.loads(body)
    if payload.get("type") == "url_verification":
        return {"challenge": payload["challenge"]}
    event = payload.get("event", {})
    is_dm = event.get("type") == "message" and event.get("channel_type") == "im" and not event.get("bot_id")
    if event.get("type") == "app_mention" or is_dm:
        question = MENTION.sub("", event.get("text", "")).strip()
        background.add_task(answer, event["channel"], event.get("thread_ts") or event["ts"], question)
    return {"ok": True}
