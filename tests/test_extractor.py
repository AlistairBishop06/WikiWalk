from wikiwalk.extractor import get_first_valid_link_from_html, is_valid_article_href


def test_first_link_ignores_infobox_and_hatnote() -> None:
    html = """
    <div class="mw-parser-output">
      <div class="hatnote"><a href="/wiki/Wrong">Wrong</a></div>
      <table class="infobox"><tr><td><a href="/wiki/Also_wrong">Also wrong</a></td></tr></table>
      <p><b>Article</b> is about <a href="/wiki/Correct_target">Correct target</a>.</p>
    </div>
    """
    assert get_first_valid_link_from_html(html) == "Correct target"


def test_first_link_rejects_non_article_namespaces() -> None:
    html = """
    <div class="mw-parser-output">
      <p><a href="/wiki/File:Example.jpg">File</a>
      <a href="/wiki/Category:Things">Category</a>
      <a href="/wiki/Real_article">Real article</a></p>
    </div>
    """
    assert get_first_valid_link_from_html(html) == "Real article"


def test_disambiguation_page_has_no_outgoing_first_link() -> None:
    html = """
    <div class="mw-parser-output">
      <p><b>Mercury</b> may refer to:</p>
      <ul><li><a href="/wiki/Mercury_(planet)">Mercury</a></li></ul>
    </div>
    """
    assert get_first_valid_link_from_html(html) is None


def test_valid_href_rules() -> None:
    assert is_valid_article_href("/wiki/Philosophy")
    assert not is_valid_article_href("/wiki/File:Thing.png")
    assert not is_valid_article_href("https://example.com")
