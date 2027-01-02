"""
Tests for the toolbar's "On this page" button (#495).

Where the right-hand "On this page" pane is not shown, a toolbar button opens
the same list as a menu. Which of the two shows is up to the stylesheet, and is
tested in a browser (``tests/visual``); these tests cover the page source.
"""

import subprocess
import sys
from collections import Counter
from pathlib import Path
from shutil import copytree, ignore_patterns

import pytest
from bs4 import BeautifulSoup

SITE = Path(__file__).parent / "sites" / "base"
WITH_SECTIONS = "page1.html"
WITHOUT_SECTIONS = "page2.html"
PAGE1 = """\
# Page 1

## First

### Inside the first

## Second, with `code`
"""


@pytest.fixture(scope="module")
def build(tmp_path_factory):
    """Return a function that builds the base site and reads one of its pages."""

    def _build(*options, notebooks=False):
        book = tmp_path_factory.mktemp("on_this_page") / "book"
        copytree(SITE, book, ignore=ignore_patterns("_build", "build_warnings.log"))
        (book / "page1.md").write_text(PAGE1, encoding="utf-8")
        out = book.parent / "html"
        if notebooks:
            (out / "_notebooks").mkdir(parents=True)
            (out / "_notebooks" / "page1.ipynb").write_text(
                '{"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}',
                encoding="utf-8",
            )
        result = subprocess.run(
            [sys.executable, "-m", "sphinx", "-b", "html", "-a", "-W", "-q"]
            + [str(book), str(out), *options],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise AssertionError(
                f"sphinx-build failed:\n{result.stdout}\n{result.stderr}"
            )
        return lambda name: BeautifulSoup(
            (out / name).read_text(encoding="utf-8"), "html.parser"
        )

    return _build


@pytest.fixture(scope="module")
def page(build):
    return build(notebooks=True)


def section_links(nav):
    """Return (depth, href, text) for each link to a section in a list."""
    return [
        (len(a.find_parents("ul")), a["href"], a.get_text(strip=True))
        for a in nav.select("ul a[href^='#']")
    ]


@pytest.mark.build
class TestOnThisPageButton:
    def test_menu_lists_what_the_pane_lists(self, page):
        soup = page(WITH_SECTIONS)
        # The toolbar's own <ul> is one more level around the menu
        pane = section_links(soup.select_one("#bd-toc-nav"))
        menu = section_links(soup.select_one(".btn__on-this-page nav"))
        assert [href for _, href, _ in pane] == [
            "#first",
            "#inside-the-first",
            "#second-with-code",
        ]
        assert [(depth - 1, *rest) for depth, *rest in menu] == pane

    def test_menu_leaves_out_the_logo_and_credit(self, page):
        menu = page(WITH_SECTIONS).select_one(".btn__on-this-page nav")
        assert menu.select("img, .logo, .powered") == []

    def test_button_follows_the_logo(self, page):
        items = page(WITH_SECTIONS).select(".qe-toolbar__main > li")
        assert [li.get("class") for li in items[-2:]] == [
            ["btn__qelogo"],
            ["btn__on-this-page"],
        ]

    def test_button_controls_the_menu_and_starts_closed(self, page):
        item = page(WITH_SECTIONS).select_one(".btn__on-this-page")
        button = item.find("button")
        assert button["aria-label"] == "On this page"
        assert button["aria-expanded"] == "false"
        assert button["aria-controls"] == item.find("nav")["id"]

    def test_button_is_hidden_until_the_script_runs(self, page):
        """Without JavaScript there must be no button that does nothing."""
        assert page(WITH_SECTIONS).select_one(".btn__on-this-page").has_attr("hidden")

    def test_no_id_is_repeated(self, page):
        soup = page(WITH_SECTIONS)
        ids = Counter(tag["id"] for tag in soup.find_all(id=True))
        assert [name for name, count in ids.items() if count > 1] == []

    def test_page_without_sections_has_no_button(self, page):
        soup = page(WITHOUT_SECTIONS)
        assert soup.select_one(".qe-toolbar") is not None
        assert soup.select_one(".btn__on-this-page") is None

    def test_download_notebook_can_give_way_on_phones(self, page):
        """The stylesheet hides it by this class where the button takes its place."""
        soup = page(WITH_SECTIONS)
        assert soup.select_one("li.btn__download-notebook a[download]") is not None

    @pytest.mark.parametrize("name", ("genindex.html", "search.html"))
    def test_generated_pages_have_no_download_button(self, page, name):
        """Sphinx-generated pages have no notebook to download."""
        assert page(name).select_one("li.btn__download-notebook") is None

    def test_page_without_a_notebook_has_no_download_button(self, page):
        """A page with no matching notebook file must not get a dead button."""
        assert page(WITHOUT_SECTIONS).select_one("li.btn__download-notebook") is None

    @pytest.mark.parametrize(
        ("options", "expected"),
        [
            ({}, "true"),
            ({"contents_autoexpand": "False"}, "false"),
            # The classic pane never expands its subsections
            ({"sticky_contents": "False"}, "false"),
        ],
    )
    def test_subsections_follow_the_pane(self, build, options, expected):
        flags = [f"-Dhtml_theme_options.{k}={v}" for k, v in options.items()]
        menu = build(*flags)(WITH_SECTIONS).select_one(".btn__on-this-page nav")
        assert menu["data-autoexpand"] == expected
