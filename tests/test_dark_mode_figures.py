"""
Tests for the figure examples in ``docs/user/dark-mode.md``.

What the class ``dark-light`` does is up to the stylesheet, and is tested in a
browser (``tests/visual``). These tests build the documented ways to write it,
and check that it reaches the image or an element around it.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

DOC = Path(__file__).parents[1] / "docs" / "user" / "dark-mode.md"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"></svg>'
CONF = """\
extensions = ["myst_nb"]
html_theme = "quantecon_book_theme"
nb_execution_mode = "force"
nb_execution_raise_on_error = True
"""
PAGE = """\
---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---
# Figure

"""
# Takes the place of an example's Matplotlib code, which the tests don't install
PLOT = f"---\nfrom IPython.display import SVG\nSVG(data='{SVG}')\n```"


@pytest.fixture(scope="module")
def content(tmp_path_factory):
    """Return a function that builds a documented example and reads its content."""
    section = DOC.read_text(encoding="utf-8").split("### Advice for authors")[1]
    examples = re.findall(r"^````md\n(.*?)^````$", section, re.M | re.S)

    def _content(directive):
        (example,) = [e for e in examples if e.startswith("```{%s}" % directive)]
        if directive == "code-cell":
            example = example.rpartition("---\n")[0] + PLOT
        site = tmp_path_factory.mktemp("figure")
        (site / "conf.py").write_text(CONF, encoding="utf-8")
        (site / "index.md").write_text(PAGE + example, encoding="utf-8")
        for name in re.findall(r"images/\S+", example):
            (site / "images").mkdir(exist_ok=True)
            (site / name).write_text(SVG, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "sphinx", "-b", "html", "-W", "-q"]
            + [str(site), str(site / "_build")],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        html = (site / "_build" / "index.html").read_text(encoding="utf-8")
        return BeautifulSoup(html, "html.parser").select_one(".qe-page__content")

    return _content


@pytest.mark.build
class TestDocumentedExamples:
    @pytest.mark.parametrize("directive", ["image", "figure", "code-cell"])
    def test_class_reaches_the_image(self, content, directive):
        page = content(directive)
        assert len(page.select("img")) == 1
        assert page.select("img.dark-light, .dark-light img")

    def test_diagram_is_part_of_the_page(self, content):
        """Only an SVG in the page itself can take the page's colours."""
        page = content("raw")
        assert page.select("svg") and not page.select("img")
