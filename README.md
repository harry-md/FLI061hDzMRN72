# FLI061hDzMRN72

The Python job converts OptiSigns support articles to Markdown and indexes them in Gemini File Search.
Heroku Scheduler runs `python main.py` daily at 05:00 UTC (12:00 in Vietnam) on an Eco one-off dyno.

[Scheduler screenshot](docs/heroku-scheduler.jpg) · [Scheduled run log](docs/last-sync.log) · [Manual GitHub Actions backup](https://github.com/harry-md/FLI061hDzMRN72/actions/workflows/daily-sync.yml)

## Run locally

1. Install uv, run `uv sync --locked` and copy `.env.sample` to `.env` if needed.
2. Set `GEMINI_API_KEY` (or `API_KEY`) and `FILE_SEARCH_STORE_NAME`. For a new store, run `uv run python -m src.rag --init` once with the key and use the printed resource name.
3. Run `uv run python main.py` to sync, then `uv run python -m src.rag` to ask the YouTube question. Run one sync at a time. Offline tests use `uv run pytest -q`.

To sync once in a container, use Docker or replace `docker` with `podman` in both commands.

```sh
docker build -t article-sync .
docker run --rm --env-file .env article-sync
```

## Indexing and updates

The job tracks YouTube, Video Wall, the 28 newest other English articles and previously indexed IDs.
It writes `articles/<id>.md` (`ARTICLES_DIR=/tmp/articles` on Heroku) and compares SHA-256 hashes with Gemini metadata. It skips matches, verifies replacements are active before deleting older versions and retains missing articles. Failures return a nonzero exit code.

Each changed or new article goes through the Python API to Gemini File Search (`gemini-embedding-2`).
Chunks span up to 400 whitespace-separated words with up to 50 words of overlap to preserve context across steps. The job logs active uploads and estimates chunks as one per nonempty file plus one per additional 350 words after the first 400, rounded up. The API does not report exact chunk counts.

## Google AI Studio demo

OptiBot uses the same store in AI Studio Build Preview. [Open the cited YouTube guide](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns).

![OptiBot answering “How do I add a YouTube video?” with five steps and the source URL](docs/ai-studio.jpg)
