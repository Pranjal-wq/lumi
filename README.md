# Lumi

Lumenfold's helpdesk bot. Ask it in Slack (`@lumi how do I get VPN access?`) and it answers with the best matching
passages from the employee handbook and the SRE runbooks, with a link to each page.

## How it works

1. `python -m lumi.ingest` loads each source's wiki export (Markdown under `SOURCES_DIR/<source>/`: `handbook`,
   `runbooks`), cuts it into
   chunks, embeds each chunk with Tessellate's hosted `bge-base-en-v1.5` and upserts them into Qdrant.
2. `uvicorn lumi.app:app` serves Slack's Events API at `/slack/events`. A question is embedded with the same model
   and the nearest chunks come back from Qdrant.

## Run it locally

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
docker run -d -p 6333:6333 qdrant/qdrant
cp .env.example .env   # add EMBEDDING_API_KEY; ask in #lumi-dev
set -a; . ./.env; set +a
python -m lumi.ingest
uvicorn lumi.app:app --reload
```

Tests need no Qdrant and no network: `pytest`.

Owner: Data and ML (#lumi-dev).
