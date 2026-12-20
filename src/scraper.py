from collections.abc import Iterator

import httpx

BASE_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles/"
PINNED_IDS = (360051014713, 33382537925267)


def fetch_batch(client: httpx.Client, existing_ids: set[int], limit: int = 30) -> Iterator[dict]:
    """Keep tracking earlier articles when new ones enter the latest batch."""
    required = existing_ids.union(PINNED_IDS)
    seen = set()
    latest_left = limit - len(PINNED_IDS)
    url = BASE_URL.rstrip("/") + ".json?per_page=100&sort_by=created_at&sort_order=desc"
    while url:
        response = client.get(url)
        response.raise_for_status()
        page = response.json()
        for article in page["articles"]:
            article_id = article["id"]
            if article_id in seen or article.get("draft"):
                continue
            if article_id not in required and latest_left <= 0:
                continue
            if article_id not in PINNED_IDS:
                latest_left -= 1
            seen.add(article_id)
            yield article
            if len(seen) >= limit and required <= seen:
                return
        url = page.get("next_page")
    if len(seen) < limit:
        raise RuntimeError(f"Expected at least {limit} articles, found {len(seen)}")


def fetch_article(article_id: int) -> dict:
    res = httpx.get(f"{BASE_URL}{article_id}.json", timeout=3)
    res.raise_for_status()

    data = res.json()
    article = data.get("article") or {}

    return article


def main() -> int:
    article = fetch_article(360051014713)
    html = article.get("body")
    print(html)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
