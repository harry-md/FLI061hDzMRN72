"""Synchronize public OptiSigns articles with one existing Gemini File Search store."""

import hashlib
import logging
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from google import genai
from google.genai import errors, types

from src.config import get_api_key, get_articles_dir, get_store_name
from src.converter import article_to_md
from src.rag import estimate_chunks, upload_document
from src.scraper import PINNED_IDS, fetch_batch

logger = logging.getLogger(__name__)
SYNC_ERRORS = (errors.APIError, httpx.HTTPError, OSError, ValueError, RuntimeError, KeyError)


def metadata(doc: types.Document) -> dict:
    return {m.key: m.string_value for m in doc.custom_metadata or []}


def inventory(client, store):
    grouped = defaultdict(list)
    for doc in client.file_search_stores.documents.list(parent=store):
        data = metadata(doc)
        key = data.get("article_id") or ""
        if not key.isdecimal() or doc.display_name != f"{key}.md" or not doc.name:
            continue
        if (data.get("article_url") or "").startswith(
            f"https://support.optisigns.com/hc/en-us/articles/{key}-"
        ):
            grouped[int(key)].append(doc)
    return grouped


def sync_article(client, store, article: dict, previous: list, directory: Path) -> Counter:
    article_id = str(article["id"])
    url = article.get("html_url") or ""
    if not (article.get("title") or "").strip() or not url.startswith(
        f"https://support.optisigns.com/hc/en-us/articles/{article_id}-"
    ):
        raise ValueError("Unexpected article title or URL")

    markdown = article_to_md(article).strip() + "\n"
    path = directory / f"{article_id}.md"
    path.write_text(markdown, encoding="utf-8")
    data = {
        "article_id": article_id,
        "article_url": url,
        "content_hash": hashlib.sha256(markdown.encode()).hexdigest(),
    }
    active = [doc for doc in previous if doc.state == types.DocumentState.STATE_ACTIVE]

    if any(doc.state == types.DocumentState.STATE_PENDING for doc in previous):
        raise RuntimeError("Previous upload still pending")
    match = next(
        (d for d in active if metadata(d).get("content_hash") == data["content_hash"]), None
    )

    if match:
        keep = match.name
        result = Counter(skipped=1)
    else:
        keep = upload_document(client, store, str(path), data)
        action = "updated" if previous else "added"
        result = Counter({action: 1}, files_embedded=1, estimated_chunks=estimate_chunks(markdown))

    # Also finish cleanup if a previous run stopped after uploading the replacement.
    for doc in previous:
        if doc.name != keep:
            client.file_search_stores.documents.delete(name=doc.name, config={"force": True})
    return result


def synchronize(client, store, directory: Path) -> Counter:
    current = inventory(client, store)
    directory.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=30, transport=httpx.HTTPTransport(retries=2)) as http:
        articles = list(fetch_batch(http, set(current)))
    logger.info("articles_fetched=%d", len(articles))

    def process(article):
        key = article["id"]
        try:
            return sync_article(client, store, article, current.get(key, []), directory)
        except SYNC_ERRORS as exc:
            logger.error(
                "article_id=%s failed=%s code=%s",
                key,
                type(exc).__name__,
                getattr(exc, "code", "-"),
            )
            return Counter(failed=1)

    # Do not purge data when an article is temporarily missing from Zendesk.
    missing = set(current).union(PINNED_IDS) - {article["id"] for article in articles}
    if missing:
        logger.error("Articles unavailable on Zendesk: %s", sorted(missing))
    counts = Counter(failed=len(missing))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(process, articles):
            counts.update(result)
    return counts


def main() -> int:
    logging.basicConfig(format="%(levelname)s %(message)s")
    logger.setLevel(logging.INFO)
    logging.getLogger("src.rag").setLevel(logging.INFO)
    try:
        store = get_store_name()
        with genai.Client(api_key=get_api_key()) as client:
            counts = synchronize(client, store, get_articles_dir())
    except SYNC_ERRORS as exc:
        logger.error("Sync failed: %s", type(exc).__name__)
        return 1
    fields = ("added", "updated", "skipped", "failed", "files_embedded", "estimated_chunks")
    logger.info("summary %s", " ".join(f"{key}={counts[key]}" for key in fields))
    return int(counts["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
