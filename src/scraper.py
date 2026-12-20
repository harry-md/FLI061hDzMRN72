import httpx

BASE_URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles/"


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
