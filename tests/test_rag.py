from google.genai import interactions

from src.rag import extract_article_urls, format_answer

BASE = "https://support.optisigns.com/hc/en-us/articles/"


def response(text, *urls):
    citations = [
        interactions.FileCitation(custom_metadata={"article_url": url} if url else None)
        for url in urls
    ]
    block = interactions.TextContent(text=text, annotations=citations)
    return interactions.Interaction(
        status="completed",
        output_text=text,
        steps=[interactions.ModelOutputStep(content=[block])],
    )


def test_first_three_distinct_sources_in_citation_order():
    a, b, c, d = [BASE + str(i) for i in (4, 2, 3, 1)]
    result = response("Answer", None, a, b, a, c, d)
    assert extract_article_urls(result) == [a, b, c]


def test_inline_link_and_source_line_are_not_duplicated():
    url = BASE + "360051014713"
    result = response(f"See [YouTube]({url}).\n\n**Article URL:** {url}", url, url)
    assert format_answer(result) == f"See YouTube.\n\nArticle URL: {url}"


def test_short_zendesk_link_and_full_metadata_url_are_one_source():
    short = BASE + "360051014713"
    full = short + "-How-to-Use-YouTube-with-OptiSigns"
    result = response(f"See [YouTube]({short}).", full)
    assert format_answer(result) == f"See YouTube.\n\nArticle URL: {full}"


def test_missing_metadata_does_not_use_model_written_source():
    result = response("Answer\nArticle URL: https://example.com", None)
    assert format_answer(result) == "Answer"


def test_no_citations():
    assert format_answer(response("No information.")) == "No information."
