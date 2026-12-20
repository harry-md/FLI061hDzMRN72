from unittest.mock import Mock

import httpx
import pytest
from google.genai import types

import main
from src.scraper import PINNED_IDS, fetch_batch

ARTICLE = {
    "id": 101,
    "title": "Setup",
    "body": "<p>Open settings.</p>",
    "html_url": "https://support.optisigns.com/hc/en-us/articles/101-Setup",
}


@pytest.mark.parametrize("apostrophe", ["'", "’"])
def test_conversion_removes_footer_and_preserves_relative_links_and_code(apostrophe):
    html = f"""
    <h2>Setup</h2><a href="/guide">Guide</a>
    <pre>first<br>  second</pre>
    <h3>That{apostrophe}s all!</h3>
    <p>OptiSigns is a leader in <a href="/">digital signage software</a>.</p>
    """
    markdown = main.article_to_md(dict(ARTICLE, body=html))
    assert "## Setup" in markdown and "[Guide](/guide)" in markdown
    assert "```\nfirst\n  second\n```" in markdown
    assert "all!" not in markdown and "leader" not in markdown


def test_pagination_deduplicates_and_keeps_older_articles():
    pages = iter([[4, 4, 3], [*PINNED_IDS, 2, 1]])

    def get_page(request):
        return httpx.Response(
            200,
            json={
                "articles": [{"id": n} for n in next(pages)],
                "next_page": "https://support.optisigns.com/page2",
            },
        )

    with httpx.Client(transport=httpx.MockTransport(get_page)) as client:
        assert [a["id"] for a in fetch_batch(client, {1}, 4)] == [4, 3, *PINNED_IDS, 1]


def document(name, data):
    return types.Document(
        name=name,
        display_name="101.md",
        state=types.DocumentState.STATE_ACTIVE,
        custom_metadata=[types.CustomMetadata(key=k, string_value=v) for k, v in data.items()],
    )


def test_delta_and_recovery_after_interrupted_cleanup(tmp_path, monkeypatch):
    upload = Mock(side_effect=["original", "replacement"])
    monkeypatch.setattr(main, "upload_document", upload)
    client = Mock()
    delete = client.file_search_stores.documents.delete

    def sync(article, previous):
        return main.sync_article(client, "store", article, previous, tmp_path)

    assert sync(ARTICLE, [])["added"] == 1
    original = document("original", upload.call_args.args[-1])
    assert sync(dict(ARTICLE, vote_sum=20), [original]) == {"skipped": 1}
    changed = dict(ARTICLE, body="<p>Open Apps.</p>")
    assert sync(changed, [original])["updated"] == 1
    delete.assert_called_once_with(name="original", config={"force": True})

    replacement = document("replacement", upload.call_args.args[-1])
    delete.reset_mock()
    assert sync(changed, [original, replacement]) == {"skipped": 1}
    delete.assert_called_once_with(name="original", config={"force": True})
    assert upload.call_count == 2


def test_failed_replacement_keeps_existing_document(tmp_path, monkeypatch):
    client = Mock()
    monkeypatch.setattr(main, "upload_document", Mock(side_effect=RuntimeError("failed")))
    with pytest.raises(RuntimeError, match="failed"):
        main.sync_article(client, "store", ARTICLE, [document("old", {})], tmp_path)
    client.file_search_stores.documents.delete.assert_not_called()
