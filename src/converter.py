from collections import Counter
from html import escape
from pathlib import Path
from typing import override

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

from src.scraper import fetch_article


class ArticleMarkdownConverter(MarkdownConverter):
    def convert_iframe(self, el, text, parent_tags) -> str:
        src = el.get("src")
        if not src:
            return ""
        if src.startswith("//"):
            src = "https:" + src

        title = el.get("title") or "Video"
        return f"[{title}]({src})"

    @override
    def convert_a(self, el, text, parent_tags) -> str:
        name = el.get("name")
        text = super().convert_a(el, text, parent_tags)

        if name:
            return f'<a name="{escape(name)}"></a>{text}'
        return text


def clean_html(soup: BeautifulSoup) -> None:
    footer_prefixes = (
        "OptiSigns is the leader in digital signage software",
        "OptiSigns is a leader in digital signage software",
        "If you have any additional questions, concerns or any feedback about OptiSigns",
    )
    paragraphs = soup.find_all("p")
    if paragraphs and paragraphs[-1].get_text(" ", strip=True).startswith(footer_prefixes):
        paragraphs[-1].decompose()
    headings = soup.find_all("h3")
    if headings and headings[-1].get_text(strip=True).replace("’", "'") == "That's all!":
        headings[-1].decompose()

    for br in soup.select("pre br"):
        br.replace_with("\n")


def article_to_md(article: dict) -> str:
    html = article.get("body") or ""

    soup = BeautifulSoup(html, "html.parser")

    clean_html(soup)

    res = ""
    res += f"# {article.get('title')}\n\n"
    res += f"Article URL: {article.get('html_url')}\n\n"

    converter = ArticleMarkdownConverter(heading_style="ATX", bullets="-")
    markdown = converter.convert_soup(soup)
    if not markdown.strip():
        raise ValueError("Missing article content")
    res += markdown
    return res


def _eda_html(html: str):
    soup = BeautifulSoup(html, "html.parser")
    headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
    for heading in headings:
        print(heading)
        print()

    anchors = soup.select("a")
    print(anchors)

    all_tags = soup.find_all(True)
    counter = Counter(tag.name for tag in all_tags)
    print(counter)


if __name__ == "__main__":
    _id = 360051014713
    article = fetch_article(_id)

    Path(f"articles/{_id}.md").write_text(article_to_md(article), encoding="utf-8")
