"""The web app: Slack events and a health check. Run with `uvicorn lumi.app:app`."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from lumi import deps, slack, store


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Refuse to start when the collection behind the alias doesn't have the model's vector size (SRE-961):
    # every question would fail with a Qdrant dimension error.
    s = deps.settings()
    store.ensure_collection(deps.qdrant(), s.collection_alias, deps.embedder().dimension)
    yield


app = FastAPI(title="Lumi", lifespan=lifespan)
app.include_router(slack.router)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}
