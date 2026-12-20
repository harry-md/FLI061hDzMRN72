from collections import Counter

from bs4 import BeautifulSoup

from src.scraper import fetch_article


def parse_html(html: str):
    soup = BeautifulSoup(html, "html.parser")
    headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
    for heading in headings:
        print(heading)
        print()

    anchors = soup.select("a")
    print(anchors)

    sss = soup.find_all(True)
    counter = Counter(sss)
    print(counter)

    # print(soup.prettify()[:5000])


if __name__ == "__main__":
    article = fetch_article(360051014713)
    html = article.get("body")
    parse_html(html)
