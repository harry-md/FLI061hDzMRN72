# FLI061hDzMRN72

Heroku Scheduler runs `python main.py` daily at 05:00 UTC (12:00 in Vietnam)
in an Eco one-off dyno using the Docker image with `ARTICLES_DIR=/tmp/articles`.
[Heroku sync log (scheduled run, 2026-12-21)](docs/last-sync.log) ·
[Manual GitHub Actions backup](https://github.com/harry-md/FLI061hDzMRN72/actions/workflows/daily-sync.yml)

## Local development

Install uv and run `uv sync --locked` from the repository root.
Copy `.env.sample` to `.env` if it does not already exist. Set `GEMINI_API_KEY`
locally. For a new store, run `uv run python -m src.rag --init` once
and copy the printed resource name to `FILE_SEARCH_STORE_NAME`.
The key is optional for offline tests.

`uv run python main.py` runs one sync using the configured store. It saves
English Markdown to `articles/<id>.md` (override with `ARTICLES_DIR`) for YouTube, Video Wall, the newest
28 other articles and any previously synced articles. Run one job at a time.
`uv run python -m src.rag` asks the YouTube question against that store.

```sh
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

## Indexing

Each upload sends one Markdown article to Gemini File Search with
`gemini-embedding-2`. We use whitespace chunks of up to 400 words with up to
50 words of overlap to keep adjacent instructions together. For each active
upload we log `files_embedded=1` and `estimated_chunks`. File Search does not
report the internal chunk count, so we estimate one window for the first
400 words and one more per 350 additional words, rounding up.

The job compares SHA-256 hashes of the final Markdown against document
metadata by Zendesk ID. It skips matches and verifies the new document is
active before removing an older version. Missing articles are retained.
Each run logs added, updated, skipped and failed counts and exits nonzero
on failure. A rerun can finish interrupted cleanup without re-uploading.

## Run once with Docker or Podman

Set both the API key and `FILE_SEARCH_STORE_NAME` in your local `.env`.
Use `podman` in place of `docker` for both commands if preferred.

```sh
docker build -t localhost/fli061hdzmrn72:job .
docker run --rm --env-file .env localhost/fli061hdzmrn72:job
```

The container runs `python main.py` as a non-root user and exits. Generated
Markdown is temporary. The next run reads sync state from Gemini.
