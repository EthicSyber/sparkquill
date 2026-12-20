"""Every page shares one main menu: Home, Quizzes, Labs, Python API and GitHub."""
from __future__ import annotations

import re

import pytest

from .conftest import ROOT

WEB = ROOT / "web"
REPO = "https://github.com/EthicSyber/sparkquill"
CURRENT = {"index.html": "./", "quizzes.html": "quizzes.html", "play.html": "quizzes.html",
           "builder.html": "quizzes.html", "terminal.html": "terminal.html", "api.html": "api.html", "about.html": None}


def nav_links(html: str) -> list[tuple[str, str, bool]]:
    nav = re.search(r'<nav id="site-nav" class="site-nav" aria-label="Main">(.*?)</nav>', html, re.S)
    assert nav, "missing the main menu"
    return [(href, re.sub(r"<[^>]+>", "", label).strip(), "aria-current" in attrs)
            for attrs, href, label in re.findall(r'<a ((?:[^>]*?)href="([^"]+)"[^>]*)>(.*?)</a>', nav.group(1), re.S)]


def test_every_page_is_covered():
    assert {p.name for p in WEB.glob("*.html")} - {"404.html"} == set(CURRENT)


@pytest.mark.parametrize("page", sorted(CURRENT))
def test_page_has_the_shared_menu(page):
    html = (WEB / page).read_text(encoding="utf-8")
    links = nav_links(html)
    assert [(href, label) for href, label, _ in links] == [
        ("./", "Home"), ("quizzes.html", "Quizzes"), ("terminal.html", "Labs"), ("api.html", "Python API"), (REPO, "GitHub")]
    assert [href for href, _, current in links if current] == ([CURRENT[page]] if CURRENT[page] else [])
    assert 'class="nav-toggle"' in html and 'aria-controls="site-nav"' in html and " hidden>" in html
    assert 'class="footer-nav"' in html and 'href="about.html"' in html
