"""Every page shares one main menu: Home, Quizzes, Labs, Academy, Docs, Python API, GitHub and PyPI icons, and the author's profile."""
from __future__ import annotations

import re

import pytest

from sparkquill.build import Project, build

from .conftest import ROOT

WEB = ROOT / "web"
REPO = "https://github.com/EthicSyber/sparkquill"
PYPI = "https://pypi.org/project/sparkquill/"
PROFILE = "https://ethicsyber.github.io/cyber-profile/"
EXTERNAL = [(REPO, "GitHub"), (PYPI, "PyPI"), (PROFILE, "EthicSyber")]
CURRENT = {"index.html": "./", "achievements.html": "./", "quizzes.html": "quizzes.html", "play.html": "quizzes.html", "stats.html": "quizzes.html",
           "progress.html": "quizzes.html",
           "builder.html": "quizzes.html", "shared.html": "quizzes.html", "lab-builder.html": "terminal.html", "terminal.html": "terminal.html", "academy.html": "academy.html",
           "api.html": "api.html", "docs.html": "docs.html", "about.html": None, "offline.html": None, "sql.html": "terminal.html", "math.html": "terminal.html", "data.html": "terminal.html",
           "speedrun.html": "terminal.html"}
#: Pages without the menu: the self-contained 404 page and the sandboxed code runner.
NO_MENU = {"404.html", "runner.html"}
MENU = [("Home", "./"), ("Quizzes", "quizzes.html"), ("Labs", "terminal.html"), ("Academy", "academy.html"),
        ("Docs", "docs.html"), ("Python API", "api.html")]


def nav_links(html: str) -> list[tuple[str, str, bool]]:
    nav = re.search(r'<nav id="site-nav" class="site-nav" aria-label="Main">(.*?)</nav>', html, re.S)
    assert nav, "missing the main menu"
    # what a screen reader hears: icons and the ">_" mark are aria-hidden, so they don't count as a label
    spoken = re.sub(r'<(svg|span)\b[^>]*aria-hidden="true"[^>]*>.*?</\1>', "", nav.group(1), flags=re.S)
    return [(href, re.sub(r"<[^>]+>", "", label).strip(), "aria-current" in attrs)
            for attrs, href, label in re.findall(r'<a ((?:[^>]*?)href="([^"]+)"[^>]*)>(.*?)</a>', spoken, re.S)]


def test_every_page_is_covered():
    assert {p.name for p in WEB.glob("*.html")} - NO_MENU == set(CURRENT)


@pytest.mark.parametrize("page", sorted(CURRENT))
def test_page_has_the_shared_menu(page):
    html = (WEB / page).read_text(encoding="utf-8")
    links = nav_links(html)
    assert [(href, label) for href, label, _ in links] == [(href, label) for label, href in MENU] + EXTERNAL
    assert [href for href, _, current in links if current] == ([CURRENT[page]] if CURRENT[page] else [])
    assert html.index('<script src="assets/js/ui/guard.js"></script>') < html.index('<script type="module"')
    assert 'class="nav-toggle"' in html and 'aria-controls="site-nav"' in html and " hidden>" in html
    assert 'class="footer-nav"' in html and 'href="about.html"' in html


def test_the_menu_is_the_same_on_every_page():
    """The icons are drawn in each page, so a change to one has to reach all of them."""
    def menu(page: str) -> str:
        html = (WEB / page).read_text(encoding="utf-8")
        return re.search(r'<nav id="site-nav".*?</nav>', html, re.S).group(0).replace(' aria-current="page"', "")

    first = menu("index.html")
    assert first.count("site-nav__glyph") == 6 and 'class="site-nav__theme" type="button"' in first
    assert [page for page in CURRENT if menu(page) != first] == []


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return build(Project(ROOT), tmp_path_factory.mktemp("nav") / "_site").out


@pytest.mark.parametrize("page", ["academy/sentinel/s02-parsing-log-lines.html", "academy/sentinel/index.html",
                                  "academy/docs/getting-started.html", "academy/reference/linq.html"])
def test_academy_pages_have_the_menu_one_level_up(site, page):
    html = (site / page).read_text(encoding="utf-8")
    links = nav_links(html)
    assert [(href, label) for href, label, _ in links] == \
        [("../../" + href.removeprefix("./"), label) for label, href in MENU] + EXTERNAL
    assert [href for href, _, current in links if current] == ["../../academy.html"]
    assert 'href="#main"' in html and 'href="../../about.html"' in html


def test_docs_pages_have_the_menu_one_level_up(site):
    html = (site / "docs/build-a-deck.html").read_text(encoding="utf-8")
    links = nav_links(html)
    assert [(href, label) for href, label, _ in links] == \
        [("../" + href.removeprefix("./"), label) for label, href in MENU] + EXTERNAL
    assert [href for href, _, current in links if current] == ["../docs.html"]
