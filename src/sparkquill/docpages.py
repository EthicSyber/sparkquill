"""The docs on the website: ``docs/*.md`` rendered as pages, and the links between them.

The guides and references named in :data:`PAGES` become ``docs/<name>.html`` in the built site, listed
by hand on ``web/docs.html``. ``docs/PYTHON.md`` has a page of its own, ``api.html``. The same files are
read on GitHub, so they are written with links that work there; :func:`site_link` turns those into
links inside the site. Pictures live in ``docs/pictures/``, one to a line: ``![What it shows](pictures/name.png)``.
"""
from __future__ import annotations

import html
import struct
from pathlib import Path
from typing import Callable

from .academy import page_chrome, page_csp
from .errors import BuildError
from .mdhtml import Rendered, render_markdown

#: File in ``docs/`` (without ``.md``) and what the page is about.
PAGES = {
    "BUILD-A-DECK": "Build your first quiz deck in the browser, step by step: questions, checks, a test run and a backup.",
    "SHARING": "Share a deck or lab with a link, a Gist or a file, and open one that somebody sent you.",
    "MATH": "Write formulas, mark answers as math, and draw graphs that people can move.",
    "CLI": "Every sparkquill command on one page, and the columns of a spreadsheet of questions.",
    "SCHEMA": "Every field of a deck and of a terminal lab, with examples.",
    "ERRORS": "What each SQ_ error code means, and the classes behind them.",
}
PICTURES = "pictures"
#: What ``docs/`` holds for every site, also for one made with ``sparkquill init``.
SOURCES = ("PYTHON.md", *(f"{name}.md" for name in PAGES), PICTURES)
SITE = "https://ethicsyber.github.io/sparkquill/"
#: Largest picture, in bytes: a guide is read on a phone too.
MAX_PICTURE_BYTES = 150_000
#: A page with more headings than this gets a box to filter its contents list.
_FILTER_OVER = 15


def page_path(name: str) -> str:
    """Where ``docs/<name>.md`` is in the built site."""
    return "api.html" if name == "PYTHON" else f"docs/{name.lower()}.html"


def site_link(folder: Path, prefix: str) -> Callable[[str], str | None]:
    """How a page ``prefix`` away from the top of the site writes a link: another doc and the site's own address
    become relative, so they work offline and on every site. ``None`` leaves a link as it is."""
    here = {name for name in ("PYTHON", *PAGES) if (folder / f"{name}.md").is_file()}

    def link(target: str) -> str | None:
        if target.startswith(SITE):
            return prefix + target[len(SITE):] or "./"
        path, mark, anchor = target.partition("#")
        if path.endswith(".md") and path[:-3] in here:
            return prefix + page_path(path[:-3]) + mark + anchor
        return None

    return link


def png_size(data: bytes) -> tuple[int, int] | None:
    """Width and height of a PNG, or ``None`` when it isn't one."""
    if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) < 24:
        return None
    return struct.unpack(">II", data[16:24])


def contents(doc: Rendered) -> str:
    """The contents list of a page: its ``##`` headings, with the ``###`` ones below them."""
    items: list[str] = []
    open_sub = False
    for heading in doc.headings:
        if heading.level > 3:
            continue
        link = f'<a href="#{html.escape(heading.id, quote=True)}">{html.escape(heading.text, quote=False)}</a>'
        if heading.level == 2:
            if open_sub:
                items.append("</ul></li>")
                open_sub = False
            elif items:
                items.append("</li>")
            items.append(f"<li>{link}")
        else:
            if not items:
                items.append("<li>")
            if not open_sub:
                items.append("<ul>")
                open_sub = True
            items.append(f"<li>{link}</li>")
    if items:
        items.append("</ul></li>" if open_sub else "</li>")
    return "<ul>" + "".join(items) + "</ul>"


def _page(template: str, title: str, about: str, doc: Rendered, site_name: str) -> str:
    prefix = "../"
    header, footer = page_chrome(template, prefix, "web/docs.html")
    many = len(doc.headings) > _FILTER_OVER
    find = ('<label class="api-filter"><span>Filter</span><input id="api-filter" type="search" autocomplete="off" spellcheck="false"></label>\n        '
            if many else "")
    heading, summary = html.escape(title, quote=False), html.escape(about, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{page_csp(template, "web/docs.html")}">
  <meta name="referrer" content="no-referrer">
  <meta name="color-scheme" content="dark">
  <meta name="theme-color" content="#05060a">
  <meta name="description" content="{summary}">
  <title>{heading} · {html.escape(site_name)}</title>
  <link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="{prefix}assets/icons/app-180.png">
  <link rel="manifest" href="{prefix}app.webmanifest">
  <link rel="stylesheet" href="{prefix}assets/css/sparkquill.css">
  <script src="{prefix}assets/js/ui/guard.js"></script>
  <script type="module" src="{prefix}assets/js/pages/api.js"></script>
</head>
<body>
  {header}
  <main id="main" tabindex="-1" class="api-page">
    <header class="api-hero panel">
      <p class="eyebrow"><a href="{prefix}docs.html">&larr; all docs</a></p>
      <h1 class="page-title">{heading}</h1>
      <p>{summary}</p>
    </header>
    <div class="api-layout">
      <aside class="api-toc panel" aria-label="Contents">
        {find}<nav id="api-toc" aria-label="On this page">{contents(doc)}</nav>
      </aside>
      <article id="api-doc" class="prose api-doc panel">
{doc.html}
      </article>
    </div>
  </main>
  {footer}
</body>
</html>
"""


def render_doc_pages(folder: Path, template: str, site_name: str = "SparkQuill") -> tuple[list[str], dict[str, str], dict[str, Path]]:
    """``(problems, {site path: html}, {site path: picture})`` for the docs in ``folder``.

    ``template`` is ``web/docs.html``, for the shared header, footer and CSP. A doc that isn't there is
    left out, so a site made before there were guides keeps building.
    """
    problems: list[str] = []
    pages: dict[str, str] = {}
    pictures: dict[str, Path] = {}

    def picture(target: str) -> tuple[int, int] | None:
        path = folder / PICTURES / target.removeprefix(f"{PICTURES}/")
        if target != f"{PICTURES}/{path.name}" or not path.is_file():
            return None
        data = path.read_bytes()
        size = png_size(data)
        if len(data) > MAX_PICTURE_BYTES:
            problems.append(f"docs/{target}: larger than {MAX_PICTURE_BYTES // 1000} kB")
        if size:
            pictures[f"docs/{target}"] = path
        return size

    for name, about in PAGES.items():
        source = folder / f"{name}.md"
        if not source.is_file():
            continue
        doc = render_markdown(source.read_text(encoding="utf-8"), map_link=site_link(folder, "../"), picture_size=picture)
        problems.extend(f"docs/{source.name}: {p}" for p in doc.problems)
        if not doc.title:
            raise BuildError(f"docs/{source.name} has no title.", hint="Start it with a line like: # My title")
        pages[page_path(name)] = _page(template, doc.title, about, doc, site_name)
    if pages and (folder / PICTURES).is_dir():
        problems.extend(f"docs/{PICTURES}/{p.name}: no page shows it" for p in sorted((folder / PICTURES).iterdir())
                        if f"docs/{PICTURES}/{p.name}" not in pictures and p.name != ".DS_Store")
    return problems, pages, pictures


__all__ = ["PAGES", "SOURCES", "contents", "page_path", "png_size", "render_doc_pages", "site_link"]
