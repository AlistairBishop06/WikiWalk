from __future__ import annotations

from bs4 import BeautifulSoup, Tag


NON_ARTICLE_NAMESPACES = {
    "book",
    "category",
    "draft",
    "file",
    "help",
    "media",
    "mediawiki",
    "module",
    "portal",
    "special",
    "talk",
    "template",
    "timedtext",
    "user",
    "wikipedia",
}

DROP_SELECTORS = [
    "table",
    ".ambox",
    ".box-More_citations_needed",
    ".box-Unreferenced",
    ".dablink",
    ".hatnote",
    ".infobox",
    ".metadata",
    ".navbox",
    ".noprint",
    ".reflist",
    ".sidebar",
    ".sistersitebox",
    ".toc",
    "figure",
    "ol.references",
    "span.mw-editsection",
    "sup.reference",
]


def normalize_title(title: str) -> str:
    return title.replace("_", " ").strip()


def is_disambiguation_html(html: str) -> bool:
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one(".mw-parser-output") or soup
    classes = set(body.get("class", []))
    if "mw-disambig" in classes:
        return True
    if body.select_one("#disambigbox, .disambig, .setindexbox"):
        return True
    short_text = body.get_text(" ", strip=True).lower()[:500]
    return "may refer to:" in short_text or "may also refer to:" in short_text


def is_valid_article_href(href: str | None) -> bool:
    if not href or not href.startswith("/wiki/"):
        return False
    target = href.removeprefix("/wiki/").split("#", 1)[0]
    if not target or target == "Main_Page":
        return False
    if ":" in target:
        namespace = target.split(":", 1)[0].replace("_", " ").lower()
        if namespace in NON_ARTICLE_NAMESPACES:
            return False
    return True


def href_to_title(href: str) -> str:
    target = href.removeprefix("/wiki/").split("#", 1)[0]
    return normalize_title(target)


def _article_body(html: str) -> Tag | BeautifulSoup:
    soup = BeautifulSoup(html, "html.parser")
    body = soup.select_one(".mw-parser-output") or soup
    for selector in DROP_SELECTORS:
        for element in body.select(selector):
            element.decompose()
    return body


def get_first_valid_link_from_html(html: str) -> str | None:
    """Extract the first valid article link from the main article text."""

    if is_disambiguation_html(html):
        return None

    body = _article_body(html)
    content_nodes = body.select("p, ul, ol")
    if not content_nodes:
        content_nodes = [body]

    for node in content_nodes:
        for link in node.find_all("a", href=True):
            classes = set(link.get("class", []))
            if "new" in classes or "external" in classes:
                continue
            href = link.get("href")
            if is_valid_article_href(href):
                return href_to_title(href)
    return None
