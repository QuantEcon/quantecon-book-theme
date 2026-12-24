"""
Tests for the heading colour of links made by a {contents} list (#500).

A {contents} list makes Sphinx wrap each heading's text in a link with class
``toc-backref``. The link takes the link colour unless a rule lets it inherit
the heading colour; the rule must also win over ``body.dark-theme a``.
"""

from pathlib import Path

THEME_DIR = Path("src/quantecon_book_theme/theme/quantecon_book_theme")
ASSETS_DIR = Path("src/quantecon_book_theme/assets")

SELECTOR = ":is(h1, h2, h3, h4, h5, h6) > a.toc-backref"


def _squash(text: str) -> str:
    return "".join(text.split())


def test_scss_lets_toc_backref_links_inherit_the_heading_colour():
    content = (ASSETS_DIR / "styles" / "_content.scss").read_text()
    assert SELECTOR in content
    assert "color: inherit" in content


def test_index_imports_dark_theme_before_content():
    content = (ASSETS_DIR / "styles" / "index.scss").read_text()
    assert content.index('@forward "dark-theme"') < content.index('@forward "content"')


def test_compiled_css_rule_wins_over_the_dark_theme_link_colour():
    css = (THEME_DIR / "static" / "styles" / "quantecon-book-theme.css").read_text()
    squashed = _squash(css)
    selector = _squash(SELECTOR)
    assert selector in squashed
    start = squashed.index(selector)
    assert "color:inherit" in squashed[start : start + 160]
    dark_link = _squash("body.dark-theme a") + "{color:var(--qe-dark-link)"
    assert dark_link in squashed
    assert start > squashed.index(dark_link)
