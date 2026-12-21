"""Count unique active OptiSigns articles in the configured Gemini File Search store."""

import sys

from google import genai
from google.genai import types

from main import SYNC_ERRORS, inventory
from src.config import get_api_key, get_store_name


def count_articles(client, store: str) -> int:
    articles = inventory(client, store)
    return sum(
        any(doc.state == types.DocumentState.STATE_ACTIVE for doc in versions)
        for versions in articles.values()
    )


def main() -> int:
    try:
        with genai.Client(api_key=get_api_key()) as client:
            count = count_articles(client, get_store_name())
    except SYNC_ERRORS as exc:
        print(f"Could not read Gemini File Search ({type(exc).__name__}).", file=sys.stderr)
        return 1
    print(f"Gemini File Search | Active articles: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
