"""The web app: Slack events and a health check. Run with `uvicorn lumi.app:app`."""

from fastapi import FastAPI

from lumi import slack

app = FastAPI(title="Lumi")
app.include_router(slack.router)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}
