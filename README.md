# Lumi

Lumenfold's helpdesk bot. Ask it in Slack (`@lumi how do I get VPN access?`) and it answers with the best matching
passages from the employee handbook, the SRE runbooks, IT's how-tos and the service catalog ("who owns
billing-api?"), with a link to each page.

## How it works

1. `python -m lumi.ingest` loads each source's wiki export (Markdown under `SOURCES_DIR/<source>/`: `handbook`,
   `runbooks`, `it-help`, `service-catalog`), cuts it into
   chunks, embeds each chunk with Tessellate's hosted `bge-base-en-v1.5` and upserts them into Qdrant.
   Only documents whose content changed since the last run are re-embedded; `--full` re-embeds a whole source.
   On `lumi-worker-1` it runs every night at 02:00 IST (`deploy/reindex-nightly.cron`).
2. `uvicorn lumi.app:app` serves Slack's Events API at `/slack/events`. A question is embedded with the same model
   and the nearest chunks come back from Qdrant.

## Qdrant collections and changing the model

Lumi reads and writes through the alias `lumi_chunks`, which points at a versioned collection (`lumi_chunks_v1`,
...). A collection's vector size is fixed when it is created and comes from the model (`lumi/embeddings.py`,
`MODELS`). To change `EMBEDDING_MODEL`, add the model to `MODELS` and run `python -m lumi.migrate`: it builds the
next collection, re-embeds everything and moves the alias when it is done. **Never drop or recreate the live
collection** (SRE-961). Full procedure: the SRE wiki runbook "Re-embedding / changing the embedding model".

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
