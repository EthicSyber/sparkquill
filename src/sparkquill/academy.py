"""The Academy: Markdown lesson tracks, reference shelves and docs, built into static pages.

Everything lives in ``academy/``::

    academy/
      README.md                      how to write lessons (not published)
      docs/NN-<slug>.md              Academy docs (getting started, lab setup, …)
      reference/_shelf.md            a reference shelf (the C# reference): title, summary, intro
      reference/NN-<slug>.md         its pages, in number order
      <lang>-reference/…             more shelves, laid out the same way (web-reference, …)
      tracks/<track>/_track.md       a track: title, school, project and an intro
      tracks/<track>/NN-<slug>.md    its lessons, in number order

Each file starts with front matter between ``---`` lines. Only the keys in
:data:`FRONT_MATTER_KEYS` are accepted, and anything else in the folder is an
error, the same strict rule as ``decks/`` and ``labs/``. Lesson ``decks`` and
``labs`` must name decks and labs that exist, and root links in the Markdown
(``/tracks/<track>/<slug>``, ``/docs/<slug>``, ``/<shelf>/<slug>``,
``/decks/<id>``, ``/labs/<id>``) must point at something real.

:func:`render_site_pages` turns the Academy into HTML files: one per lesson and
page, one index per track and section. The header and footer come from
``web/academy.html``, so every page shares the site menu. :func:`build_academy_catalog`
writes ``academy/index.json`` for the browser (progress, notes, search).

A slug is the file name without its number, so files can be renumbered freely
but slugs must never change: progress and notes are keyed by ``<section>/<slug>``.
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote, unquote

from .errors import LessonValidationError, SearchIndexError, SparkQuillError, wrap_error
from .generate import TOPICS
from .mdhtml import Heading, render_markdown
from .tags import describe_tag, sort_tags

__all__ = [
    "ACADEMY_INDEX_SCHEMA", "ACADEMY_SEARCH_SCHEMA", "MAX_SEARCH_BYTES", "FRONT_MATTER_KEYS",
    "Academy", "AcademyPage", "Shelf", "Track", "build_academy_catalog", "build_academy_search", "load_academy", "parse_front_matter", "render_academy_home", "render_site_pages",
]

ACADEMY_INDEX_SCHEMA = "sparkquill.academy/1"
ACADEMY_SEARCH_SCHEMA = "sparkquill.academy-search/1"
MAX_SEARCH_BYTES = 12 * 1024 * 1024  # the browser fetches it whole on the first search, compressed to about a third
SECTIONS = ("docs",)
SHELF = re.compile(r"^(?:reference|[a-z0-9][a-z0-9-]{0,40}-reference)$")
FRONT_MATTER_KEYS = {
    "track": ("title", "summary", "project", "school", "order", "tags", "decks", "labs", "quiz"),
    "shelf": ("title", "summary", "order", "tags"),
    "lesson": ("title", "summary", "group", "status", "tags", "decks", "labs"),
    "page": ("title", "summary", "group", "tags", "decks", "labs"),
}
REQUIRED_KEYS = {"track": ("title", "summary", "school"), "shelf": ("title", "summary"),
                 "lesson": ("title",), "page": ("title",)}
STATUSES = ("outline",)
MAX_TITLE = 120
MAX_SUMMARY = 400
MAX_LINKS = 8
MAX_TAGS = 8

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
FILE = re.compile(r"^([0-9]{2,3})-([a-z0-9][a-z0-9-]{0,62})\.md$")
_KEY = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):[ \t]*(.*)$")
_ITEM_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


@dataclass
class AcademyPage:
    """One lesson, doc or reference page."""

    section: str          # a track id, "docs" or a shelf id such as "reference"
    slug: str
    number: int
    title: str
    summary: str = ""
    group: str = ""
    outline: bool = False
    decks: list[str] = field(default_factory=list)
    labs: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    body: str = ""
    source: str = ""

    @property
    def key(self) -> str:
        """Stable id for progress and notes, e.g. ``sentinel/s02-parsing-log-lines``."""
        return f"{self.section}/{self.slug}"

    @property
    def path(self) -> str:
        """Where the page is published, relative to the site root."""
        return f"academy/{self.section}/{self.slug}.html"


@dataclass
class Track:
    """A track: its ``_track.md`` and its lessons in order."""

    id: str
    title: str
    summary: str
    school: str
    project: str = ""
    order: int = 0
    decks: list[str] = field(default_factory=list)
    labs: list[str] = field(default_factory=list)
    intro: str = ""
    lessons: list[AcademyPage] = field(default_factory=list)
    quiz: str = ""
    tags: list[str] = field(default_factory=list)

    @property
    def written(self) -> int:
        return sum(1 for lesson in self.lessons if not lesson.outline)


@dataclass
class Shelf:
    """A reference shelf: ``<shelf>/_shelf.md`` and its pages in order (``reference`` is the C# shelf)."""

    id: str
    title: str
    summary: str
    order: int = 0
    intro: str = ""
    pages: list[AcademyPage] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)


@dataclass
class Academy:
    tracks: list[Track] = field(default_factory=list)
    docs: list[AcademyPage] = field(default_factory=list)
    shelves: list[Shelf] = field(default_factory=list)

    @property
    def reference(self) -> list[AcademyPage]:
        """The C# reference shelf's pages (the shelf with id ``reference``)."""
        return self.section("reference") or []

    def shelf(self, name: str) -> Shelf | None:
        return next((s for s in self.shelves if s.id == name), None)

    def pages(self) -> Iterable[AcademyPage]:
        """Every page, docs first, then tracks in order, then the reference shelves in order."""
        yield from self.docs
        for track in self.tracks:
            yield from track.lessons
        for shelf in self.shelves:
            yield from shelf.pages

    def section(self, name: str) -> list[AcademyPage] | None:
        if name == "docs":
            return self.docs
        shelf = self.shelf(name)
        if shelf is not None:
            return shelf.pages
        track = next((t for t in self.tracks if t.id == name), None)
        return track.lessons if track else None


# ---------------------------------------------------------------- front matter

def _scalar(raw: str, path: str, issues: list[dict[str, str]]) -> Any:
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        items = [x.strip().strip("\"'") for x in raw[1:-1].split(",") if x.strip()]
        return items
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        inner = raw[1:-1]
        return inner.replace('\\"', '"').replace("\\\\", "\\") if raw[0] == '"' else inner.replace("''", "'")
    if raw[:1] in "\"'" and not (len(raw) >= 2 and raw[-1] == raw[0]):
        issues.append({"path": path, "message": "has an unclosed quote or list"})
    return raw


def parse_front_matter(text: str, *, source: str = "page") -> tuple[dict[str, Any], str]:
    """Split ``text`` into ``(front_matter, body)``. Raises LessonValidationError on broken front matter."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("\ufeff"):
        text = text[1:]
    if not text.startswith("---\n"):
        raise LessonValidationError(f"{source} has no front matter.",
                                    [{"path": "front matter", "message": "the file must start with a --- line"}])
    end = text.find("\n---\n", 3)
    if end < 0 and text.endswith("\n---"):
        end = len(text) - 4
    if end < 0:
        raise LessonValidationError(f"{source} front matter is never closed.",
                                    [{"path": "front matter", "message": "needs a closing --- line"}])
    issues: list[dict[str, str]] = []
    meta: dict[str, Any] = {}
    for n, line in enumerate(text[4:end].split("\n"), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _KEY.match(line)
        if not m:
            issues.append({"path": f"line {n}", "message": "is not a key: value line"})
            continue
        key = m.group(1)
        if key in meta:
            issues.append({"path": key, "message": "appears twice"})
            continue
        meta[key] = _scalar(m.group(2), key, issues)
    if issues:
        raise LessonValidationError(f"{source} has broken front matter.", issues)
    return meta, text[end + 5:]


def _check_meta(meta: dict[str, Any], kind: str, issues: list[dict[str, str]],
                deck_ids: set[str] | None, lab_ids: set[str] | None) -> None:
    allowed = FRONT_MATTER_KEYS[kind]
    for key in meta:
        if key not in allowed:
            issues.append({"path": key, "message": f"is not allowed here (allowed: {', '.join(allowed)})"})
    for key in REQUIRED_KEYS[kind]:
        if not isinstance(meta.get(key), str) or not meta.get(key, "").strip():
            issues.append({"path": key, "message": "is required"})
    for key, limit in (("title", MAX_TITLE), ("summary", MAX_SUMMARY), ("group", MAX_TITLE),
                       ("project", MAX_TITLE), ("school", MAX_TITLE)):
        value = meta.get(key)
        if value is None:
            continue
        if not isinstance(value, str):
            issues.append({"path": key, "message": "must be text"})
        elif len(value) > limit:
            issues.append({"path": key, "message": f"must be at most {limit} characters"})
    if "status" in meta and meta["status"] not in STATUSES:
        issues.append({"path": "status", "message": f"must be one of: {', '.join(STATUSES)}"})
    if "order" in meta and not (isinstance(meta["order"], str) and meta["order"].isdigit()):
        issues.append({"path": "order", "message": "must be a whole number"})
    for key, known in (("decks", deck_ids), ("labs", lab_ids)):
        if key not in meta:
            continue
        value = meta[key]
        if not isinstance(value, list):
            issues.append({"path": key, "message": "must be a list like [a, b]"})
            continue
        if len(value) > MAX_LINKS:
            issues.append({"path": key, "message": f"must list at most {MAX_LINKS}"})
        for i, item in enumerate(value):
            if not _ITEM_ID.match(item):
                issues.append({"path": f"{key}[{i}]", "message": "is not a valid id"})
            elif known is not None and item not in known:
                issues.append({"path": f"{key}[{i}]", "message": f"no {key[:-1]} with id {item!r}"})
        if len(set(value)) != len(value):
            issues.append({"path": key, "message": "lists the same id twice"})
    if "tags" in meta:
        tags = meta["tags"]
        if not isinstance(tags, list):
            issues.append({"path": "tags", "message": "must be a list like [a, b]"})
        else:
            if len(tags) > MAX_TAGS:
                issues.append({"path": "tags", "message": f"must list at most {MAX_TAGS}"})
            for i, tag in enumerate(tags):
                if not SLUG.match(tag):
                    issues.append({"path": f"tags[{i}]", "message": "must be lower case letters, digits and hyphens"})
            if len(set(tags)) != len(tags):
                issues.append({"path": "tags", "message": "lists the same tag twice"})
    if "quiz" in meta:
        quiz = meta["quiz"]
        if not isinstance(quiz, str) or not _ITEM_ID.match(quiz):
            issues.append({"path": "quiz", "message": "must be one deck id"})
        elif deck_ids is not None and quiz not in deck_ids:
            issues.append({"path": "quiz", "message": f"no deck with id {quiz!r}"})


# ---------------------------------------------------------------- loading

@dataclass
class AcademyReport:
    """What :func:`load_academy` found: the Academy, plus every problem as ``(path, error)``."""

    academy: Academy
    errors: list[tuple[str, SparkQuillError]] = field(default_factory=list)

    @property
    def problems(self) -> list[str]:
        return [f"academy/{path}: {err.user_message}" for path, err in self.errors]


def _read(path: Path, rel: str, kind: str, report: AcademyReport,
          deck_ids: set[str] | None, lab_ids: set[str] | None) -> tuple[dict[str, Any], str] | None:
    try:
        text = path.read_text(encoding="utf-8")
        meta, body = parse_front_matter(text, source=rel)
    except SparkQuillError as err:
        report.errors.append((rel, err))
        return None
    except (OSError, UnicodeDecodeError) as err:
        report.errors.append((rel, wrap_error(err, LessonValidationError, f"{rel} could not be read.")))
        return None
    issues: list[dict[str, str]] = []
    _check_meta(meta, kind, issues, deck_ids, lab_ids)
    if issues:
        report.errors.append((rel, LessonValidationError(f"{rel} breaks the lesson format.", issues)))
        return None
    return meta, body


def _load_pages(folder: Path, section: str, kind: str, report: AcademyReport, rel_base: str,
                deck_ids: set[str] | None, lab_ids: set[str] | None, allow: tuple[str, ...] = ()) -> list[AcademyPage]:
    pages: list[AcademyPage] = []
    slugs: dict[str, str] = {}
    for p in sorted(folder.iterdir()):
        rel = f"{rel_base}/{p.name}"
        if p.name in allow:
            continue
        m = FILE.match(p.name)
        if p.is_dir() or not m:
            report.errors.append((rel, LessonValidationError(
                f"{rel} is not a lesson file.",
                [{"path": "file", "message": "lessons are named NN-<slug>.md (lower case, digits and hyphens)"}])))
            continue
        number, slug = int(m.group(1)), m.group(2)
        if slug in slugs:
            report.errors.append((rel, LessonValidationError(
                f"{rel} reuses a slug.", [{"path": "file", "message": f"slug {slug!r} is also used by {slugs[slug]}"}])))
            continue
        slugs[slug] = p.name
        loaded = _read(p, rel, kind, report, deck_ids, lab_ids)
        if loaded is None:
            continue
        meta, body = loaded
        pages.append(AcademyPage(
            section=section, slug=slug, number=number, title=meta["title"].strip(),
            summary=meta.get("summary", "").strip(), group=meta.get("group", "").strip(),
            outline=meta.get("status") == "outline", decks=list(meta.get("decks", [])),
            labs=list(meta.get("labs", [])), tags=list(meta.get("tags", [])), body=body, source=rel))
    pages.sort(key=lambda page: (page.number, page.slug))
    return pages


def load_academy(folder: str | Path, *, deck_ids: Iterable[str] | None = None,
                 lab_ids: Iterable[str] | None = None) -> AcademyReport:
    """Load ``academy/``. Every problem is collected in the report; nothing is skipped silently.

    With ``deck_ids`` / ``lab_ids``, ``decks:`` and ``labs:`` in front matter must name one of them.
    """
    folder = Path(folder)
    decks = set(deck_ids) if deck_ids is not None else None
    labs = set(lab_ids) if lab_ids is not None else None
    report = AcademyReport(Academy())
    if not folder.is_dir():
        return report
    shelf_dirs: list[Path] = []
    for p in sorted(folder.iterdir()):
        if p.name == "README.md" or (p.is_dir() and p.name in (*SECTIONS, "tracks")):
            continue
        if p.is_dir() and SHELF.match(p.name):
            shelf_dirs.append(p)
            continue
        report.errors.append((p.name, LessonValidationError(
            f"{p.name} does not belong in academy/.",
            [{"path": "file", "message": "academy/ holds README.md, docs/, tracks/, reference/ and "
                                         "<lang>-reference/ shelves only"}])))
    if (folder / "docs").is_dir():
        report.academy.docs = _load_pages(folder / "docs", "docs", "page", report, "docs", decks, labs)
    for d in shelf_dirs:
        if not (d / "_shelf.md").is_file():
            report.errors.append((d.name, LessonValidationError(
                f"{d.name} has no _shelf.md.", [{"path": "_shelf.md", "message": "every reference shelf needs one"}])))
            continue
        loaded = _read(d / "_shelf.md", f"{d.name}/_shelf.md", "shelf", report, decks, labs)
        pages = _load_pages(d, d.name, "page", report, d.name, decks, labs, allow=("_shelf.md",))
        if loaded is None:
            continue
        meta, intro = loaded
        report.academy.shelves.append(Shelf(
            id=d.name, title=meta["title"].strip(), summary=meta["summary"].strip(),
            order=int(meta.get("order", "0")), intro=intro, pages=pages, tags=list(meta.get("tags", []))))
    report.academy.shelves.sort(key=lambda s: (s.order, s.id))
    tracks_dir = folder / "tracks"
    if tracks_dir.is_dir():
        for d in sorted(tracks_dir.iterdir()):
            rel = f"tracks/{d.name}"
            if not d.is_dir() or not SLUG.match(d.name) or d.name in SECTIONS or SHELF.match(d.name):
                report.errors.append((rel, LessonValidationError(
                    f"{rel} is not a track folder.",
                    [{"path": "track", "message": "tracks/ holds one folder per track, named like my-track "
                                                  "(not docs, reference or *-reference)"}])))
                continue
            if not (d / "_track.md").is_file():
                report.errors.append((rel, LessonValidationError(
                    f"{rel} has no _track.md.", [{"path": "_track.md", "message": "every track needs one"}])))
                continue
            loaded = _read(d / "_track.md", f"{rel}/_track.md", "track", report, decks, labs)
            lessons = _load_pages(d, d.name, "lesson", report, rel, decks, labs, allow=("_track.md",))
            if loaded is None:
                continue
            meta, intro = loaded
            report.academy.tracks.append(Track(
                id=d.name, title=meta["title"].strip(), summary=meta["summary"].strip(), school=meta["school"].strip(),
                project=meta.get("project", "").strip(), order=int(meta.get("order", "0")),
                decks=list(meta.get("decks", [])), labs=list(meta.get("labs", [])), intro=intro, lessons=lessons,
                quiz=meta.get("quiz", ""), tags=list(meta.get("tags", []))))
    report.academy.tracks.sort(key=lambda t: (t.order, t.id))
    return report


# ---------------------------------------------------------------- links

def link_resolver(academy: Academy, deck_ids: Iterable[str], lab_ids: Iterable[str]):
    """Map root links in lesson Markdown to hrefs that work from any page in ``academy/<section>/``."""
    pages = {page.key for page in academy.pages()}
    tracks = {t.id for t in academy.tracks}
    sections = {*SECTIONS, *(s.id for s in academy.shelves)}
    decks, labs = set(deck_ids), set(lab_ids)
    endless = {f"generate:{topic.id}" for topic in TOPICS}

    def resolve(target: str) -> str | None:
        path, _, frag = target.partition("#")
        frag = f"#{frag}" if frag else ""
        parts = path.strip("/").split("/")
        if parts[0] == "tracks" and len(parts) == 2 and parts[1] in tracks:
            return f"../{parts[1]}/index.html{frag}"
        if parts[0] == "tracks" and len(parts) == 3 and f"{parts[1]}/{parts[2]}" in pages:
            return f"../{parts[1]}/{parts[2]}.html{frag}"
        if parts[0] in sections and len(parts) == 1:
            return f"../{parts[0]}/index.html{frag}"
        if parts[0] in sections and len(parts) == 2 and f"{parts[0]}/{parts[1]}" in pages:
            return f"../{parts[0]}/{parts[1]}.html{frag}"
        if parts == ["academy"]:
            return f"../../academy.html{frag}"
        if parts[0] == "decks" and len(parts) == 2 and parts[1] in decks:
            return f"../../play.html?deck={parts[1]}"
        if parts[0] == "decks" and len(parts) == 2 and parts[1] in endless:
            return f"../../play.html?deck={parts[1]}"  # new questions on every run
        if parts[0] == "labs" and len(parts) == 2 and parts[1] in labs:
            return f"../../terminal.html?lab={parts[1]}"
        if parts == ["sql-console"]:  # /sql-console or /sql-console#<exercise id>
            return f"../../sql.html{frag}"
        if parts == ["data-dashboard"]:  # /data-dashboard or /data-dashboard#<practice file id>
            return f"../../data.html{frag}"
        if parts == ["math"]:  # /math or /math#<a line of math>
            return f"../../math.html#{quote(unquote(frag[1:]), safe='')}" if frag else "../../math.html"
        return None

    return resolve


# ---------------------------------------------------------------- HTML

def _e(text: str) -> str:
    return html.escape(text, quote=True)


_HREF = re.compile(r'(\s(?:href|src))="(?!https?:|mailto:|#|data:)([^"]*)"')


def page_chrome(template: str, prefix: str, source: str = "web/academy.html") -> tuple[str, str]:
    """The site header and footer from the page ``source``, with links fixed for a page ``prefix`` deep."""
    header = re.search(r'<a class="skip-link".*?</header>', template, re.S)
    footer = re.search(r'<footer class="site-footer">.*?</footer>', template, re.S)
    if not header or not footer:
        raise LessonValidationError(f"{source} has no site header or footer to copy.",
                                    [{"path": source, "message": "needs <header class=\"site-header\"> and "
                                                                             "<footer class=\"site-footer\">"}])

    def fix(chunk: str) -> str:
        def sub(m: re.Match[str]) -> str:
            target = m.group(2)
            if target == "./":
                return f'{m.group(1)}="{prefix}"'
            return f'{m.group(1)}="{prefix}{target}"'
        return _HREF.sub(sub, chunk).replace('href="' + prefix + '#main"', 'href="#main"')

    return fix(header.group(0)), fix(footer.group(0))


def page_csp(template: str, source: str = "web/academy.html") -> str:
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', template)
    if not m:
        raise LessonValidationError(f"{source} has no Content-Security-Policy to copy.",
                                    [{"path": source, "message": "needs a CSP meta tag"}])
    return m.group(1)


def _page(template: str, *, title: str, description: str, body: str, data: dict[str, str], script: str,
          site_name: str) -> str:
    prefix = "../../"
    header, footer = page_chrome(template, prefix)
    attrs = "".join(f' data-{k}="{_e(v)}"' for k, v in data.items())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{page_csp(template)}">
  <meta name="referrer" content="no-referrer">
  <meta name="color-scheme" content="dark">
  <meta name="theme-color" content="#05060a">
  <meta name="description" content="{_e(description)}">
  <title>{_e(title)} · {_e(site_name)} Academy</title>
  <link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="{prefix}assets/icons/app-180.png">
  <link rel="manifest" href="{prefix}app.webmanifest">
  <link rel="stylesheet" href="{prefix}assets/css/sparkquill.css">
  <script src="{prefix}assets/js/ui/guard.js"></script>
  <script type="module" src="{prefix}assets/js/pages/{script}"></script>
</head>
<body>
  {header}
  <main id="main" tabindex="-1" class="academy"{attrs}>
{body}
  </main>
  {footer}
</body>
</html>
"""


def _tag_spans(tags: list[str], element: str) -> str:
    out = []
    for tag in sort_tags(tags):
        about = describe_tag(tag)
        group = about["group"]
        name = "" if group == "topic" else f'<span class="visually-hidden">{group.capitalize()}: </span>'
        title = f' title="{_e(about["full"])}"' if "full" in about else ""
        out.append(f'<{element} class="tag tag--{group}"{title}>{name}{html.escape(about["label"], quote=False)}</{element}>')
    return " ".join(out)


def _tag_list(tags: list[str]) -> str:
    """What a page covers, what it is aimed at and which exam it helps with, as in ``ui/tags.js``."""
    return f'<ul class="tags" aria-label="Tags">{_tag_spans(tags, "li")}</ul>' if tags else ""


def _toc(headings: list[Heading]) -> str:
    items = [h for h in headings if h.level in (2, 3)]
    if not items:
        return ""
    lis = "".join(f'<li class="toc__item toc__item--h{h.level}"><a href="#{_e(h.id)}">{html.escape(h.text, quote=False)}</a></li>'
                  for h in items)
    return (f'<nav class="course__toc" aria-label="On this page"><details class="toc__details" open data-toc>'
            f'<summary class="toc__title">On this page</summary><ol class="toc">{lis}</ol></details></nav>')


def _practice(decks: list[str], labs: list[str], deck_titles: dict[str, str], lab_titles: dict[str, str],
              quiz: tuple[str, str, str] | None = None, *, site_name: str) -> str:
    """The "Practice in SparkQuill" links (with the site's own name). ``quiz`` is ``(deck id, category or "", label)``: the track's
    lesson quiz, filtered to one lesson's questions when a category is given."""
    if not decks and not labs and not quiz:
        return ""
    links = []
    if quiz:
        deck, category, label = quiz
        href = f"../../play.html?deck={quote(deck)}" + (f"&category={quote(category)}" if category else "")
        links.append(f'<li><a class="practice__link practice__link--quiz" href="{_e(href)}"><span class="practice__kind">Quiz</span>'
                     f'{html.escape(label, quote=False)}</a></li>')
    links += [f'<li><a class="practice__link" href="../../play.html?deck={_e(d)}"><span class="practice__kind">Quiz</span>'
             f'{html.escape(deck_titles.get(d, d), quote=False)}</a></li>' for d in decks]
    links += [f'<li><a class="practice__link" href="../../terminal.html?lab={_e(lab)}"><span class="practice__kind">Lab</span>'
              f'{html.escape(lab_titles.get(lab, lab), quote=False)}</a></li>' for lab in labs]
    return (f'<section class="practice" aria-labelledby="practice-title"><h2 id="practice-title" class="practice__title">'
            f'Practice in {html.escape(site_name, quote=False)}</h2><ul class="practice__list">{"".join(links)}</ul></section>')


def _guides(academy: Academy, key: str) -> dict[str, list[dict[str, str]]]:
    guides: dict[str, list[dict[str, str]]] = {}
    for shelf in academy.shelves:
        for page in shelf.pages:
            for name in getattr(page, key):
                guides.setdefault(name, []).append({"title": page.title, "url": page.path})
    return guides


def deck_guides(academy: Academy) -> dict[str, list[dict[str, str]]]:
    """The reference pages that name a deck in ``decks:``, by deck id: its study guides, in shelf order."""
    return _guides(academy, "decks")


def lab_guides(academy: Academy) -> dict[str, list[dict[str, str]]]:
    """The reference pages that name a lab in ``labs:``, by lab id: its study guides, in shelf order."""
    return _guides(academy, "labs")


def _section_title(academy: Academy, section: str) -> tuple[str, str]:
    """(title, index href) for a section, from a page in it."""
    if section == "docs":
        return "Docs", "index.html"
    shelf = academy.shelf(section)
    if shelf is not None:
        return shelf.title, "index.html"
    track = next(t for t in academy.tracks if t.id == section)
    return track.title, "index.html"


def _lesson_list(pages: list[AcademyPage]) -> str:
    out: list[str] = []
    group = None
    for page in pages:
        if page.group != group:
            if group is not None:
                out.append("</ol>")
            group = page.group
            if group:
                out.append(f'<h3 class="lesson-list__group">{html.escape(group, quote=False)}</h3>')
            out.append('<ol class="lesson-list">')
        status = '<span class="tag tag--outline">outline</span>' if page.outline else ""
        summary = f'<span class="lesson-list__summary">{html.escape(page.summary, quote=False)}</span>' if page.summary else ""
        out.append(f'<li class="lesson-list__item" data-key="{_e(page.key)}"><a class="lesson-list__link" href="{_e(page.slug)}.html">'
                   f'<span class="lesson-list__title">{html.escape(page.title, quote=False)}</span>{status}</a>{summary}'
                   f'<span class="lesson-list__done" data-done-mark hidden>&#x2713; done</span></li>')
    if group is not None or pages:
        out.append("</ol>")
    return "".join(out)


def render_site_pages(academy: Academy, template: str, *, deck_titles: dict[str, str],
                      lab_titles: dict[str, str],
                      deck_categories: dict[str, set[str]] | None = None,
                      site_name: str = "SparkQuill") -> tuple[dict[str, str], list[str]]:
    """Return ``({site path: html}, problems)`` for every Academy page and index.

    ``template`` is ``web/academy.html`` (for the shared header, footer and CSP).
    ``problems`` lists broken links and bad Markdown, as ``academy/<file>: …``.
    ``deck_categories`` maps deck ids to their question categories; a lesson in a track with a ``quiz``
    deck links to that quiz filtered to the category named exactly like the lesson's title.
    ``site_name`` goes in page titles and the practice box.
    """
    categories = deck_categories or {}
    files: dict[str, str] = {}
    problems: list[str] = []
    resolve = link_resolver(academy, deck_titles, lab_titles)

    def render(md: str, source: str):
        doc = render_markdown(md, extended=True, skip_title=False, resolve_link=resolve)
        problems.extend(f"academy/{source}: {p}" for p in doc.problems)
        return doc

    def lesson_quiz(track: Track | None, page: AcademyPage) -> tuple[str, str, str] | None:
        if track is None or not track.quiz or page.title not in categories.get(track.quiz, set()):
            return None
        return track.quiz, page.title, "Quiz on this lesson"

    sections: list[tuple[str, list[AcademyPage], Track | Shelf | None]] = [("docs", academy.docs, None)]
    sections += [(t.id, t.lessons, t) for t in academy.tracks]
    sections += [(s.id, s.pages, s) for s in academy.shelves]

    for section, pages, owner in sections:
        if not pages and owner is None:
            continue
        track = owner if isinstance(owner, Track) else None
        section_title, _ = _section_title(academy, section)
        for i, page in enumerate(pages):
            doc = render(page.body, page.source)
            prev = pages[i - 1] if i else None
            nxt = pages[i + 1] if i + 1 < len(pages) else None
            pager = '<nav class="pager" aria-label="Lessons">'
            pager += (f'<a class="pager__link pager__link--prev" href="{_e(prev.slug)}.html" rel="prev">'
                      f'<span class="pager__dir">&larr; Previous</span>{html.escape(prev.title, quote=False)}</a>') if prev else "<span></span>"
            pager += (f'<a class="pager__link pager__link--next" href="{_e(nxt.slug)}.html" rel="next">'
                      f'<span class="pager__dir">Next &rarr;</span>{html.escape(nxt.title, quote=False)}</a>') if nxt else "<span></span>"
            pager += "</nav>"
            outline = ('<p class="course__outline" role="note"><span class="tag tag--outline">outline</span> '
                       'This lesson is planned but not written yet. The plan below shows what it will cover.</p>') if page.outline else ""
            eyebrow = html.escape(page.group or section_title, quote=False)
            summary = f'<p class="page-lead">{html.escape(page.summary, quote=False)}</p>' if page.summary else ""
            body = f"""    <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="../../academy.html">Academy</a></li><li><a href="index.html">{html.escape(section_title, quote=False)}</a></li><li aria-current="page">{html.escape(page.title, quote=False)}</li></ol></nav>
    <div class="course">
      {_toc(doc.headings)}
      <article class="course__main">
        <header class="course__head">
          <p class="eyebrow">// {eyebrow}</p>
          <h1 class="page-title">{html.escape(page.title, quote=False)}</h1>
          {summary}
          {_tag_list(page.tags)}
          {outline}
        </header>
        <div class="course__body">
{doc.html}
        </div>
        {_practice(page.decks, page.labs, deck_titles, lab_titles, lesson_quiz(track, page), site_name=site_name)}
        <section class="course__progress" aria-label="Your progress" data-progress hidden></section>
        <section class="notes" aria-labelledby="notes-title" data-notes hidden><h2 id="notes-title" class="notes__title">Your notes</h2></section>
        {pager}
      </article>
    </div>"""
            files[page.path] = _page(template, title=page.title, description=page.summary or section_title, body=body,
                                     data={"page": "lesson", "key": page.key, "outline": "true" if page.outline else "false"},
                                     script="lesson.js", site_name=site_name)
        # the section index
        if track is not None:
            intro = render(track.intro, f"tracks/{track.id}/_track.md")
            project = (f'<p class="track__project"><span class="tag">project</span> {html.escape(track.project, quote=False)}</p>'
                       if track.project else "")
            head_title, lead, eyebrow = track.title, track.summary, track.school
            whole = (track.quiz, "", f"{deck_titles.get(track.quiz, track.quiz)}: every lesson") if track.quiz else None
            extra = f'{project}<div class="course__body track__intro">{intro.html}</div>{_practice(track.decks, track.labs, deck_titles, lab_titles, whole, site_name=site_name)}'
            count = f"{track.written} of {len(track.lessons)} lessons written"
        elif isinstance(owner, Shelf):
            intro = render(owner.intro, f"{owner.id}/_shelf.md")
            head_title, lead, eyebrow = owner.title, owner.summary, "Reference"
            extra = f'<div class="course__body track__intro">{intro.html}</div>' if intro.html.strip() else ""
            count = f"{len(pages)} pages"
        else:
            head_title = section_title
            lead = "Setup guides and how the Academy works."
            eyebrow, extra, count = "Academy", "", f"{len(pages)} pages"
        body = f"""    <nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="../../academy.html">Academy</a></li><li aria-current="page">{html.escape(head_title, quote=False)}</li></ol></nav>
    <section class="page-head">
      <p class="eyebrow">// {html.escape(eyebrow, quote=False)}</p>
      <h1 class="page-title">{html.escape(head_title, quote=False)}</h1>
      <p class="page-lead">{html.escape(lead, quote=False)}</p>
      {_tag_list(owner.tags if owner else [])}
      <p class="track__count muted">{count}</p>
      <div class="track__meter" data-track-meter hidden><div class="meter"><span class="meter__fill"></span></div><span class="track__meter-label"></span></div>
    </section>
    {extra}
    <section class="track__lessons" aria-labelledby="lessons-title">
      <h2 id="lessons-title" class="section-title">{"Lessons" if track else "Pages"}</h2>
      {_lesson_list(pages)}
    </section>"""
        files[f"academy/{section}/index.html"] = _page(template, title=head_title, description=lead, body=body,
                                                       data={"page": "section", "section": section}, script="lesson.js", site_name=site_name)
    return files, problems


def _card(href: str, key: str, title: str, summary: str, meta: str, project: str = "",
          tags: Iterable[str] = ()) -> str:
    shown = f'<span class="track-card__tags">{_tag_spans(list(tags), "span")}</span>' if tags else ""
    proj = f'<span class="track-card__project"><span class="tag">project</span> {html.escape(project, quote=False)}</span>' if project else ""
    return (f'<a class="track-card panel" href="{_e(href)}" data-section="{_e(key)}">'
            f'<span class="track-card__title">{html.escape(title, quote=False)}</span>'
            f'<span class="track-card__text">{html.escape(summary, quote=False)}</span>{shown}{proj}'
            f'<span class="track-card__meta">{html.escape(meta, quote=False)}</span>'
            f'<span class="track-card__meter" data-meter hidden><span class="meter"><span class="meter__fill"></span></span>'
            f'<span class="track-card__done"></span></span></a>')


def render_academy_home(academy: Academy) -> str:
    """The static track cards for ``academy.html`` (the page script adds progress on top)."""
    out: list[str] = []
    schools: dict[str, list[Track]] = {}
    for track in academy.tracks:
        schools.setdefault(track.school, []).append(track)
    for n, (school, tracks) in enumerate(schools.items(), start=1):
        cards = "".join(_card(f"academy/{t.id}/index.html", t.id, t.title, t.summary,
                              f"{len(t.lessons)} lessons · {t.written} written", t.project, t.tags) for t in tracks)
        out.append(f'<section class="library" aria-labelledby="school-{n}"><div class="library__bar">'
                   f'<h2 id="school-{n}" class="section-title">{html.escape(school, quote=False)}</h2></div>'
                   f'<div class="track-grid">{cards}</div></section>')
    shelf = []
    if academy.docs:
        shelf.append(_card("academy/docs/index.html", "docs", "Docs", "Getting started, lab setup, how to learn here, "
                           "and how to add your own lessons.", f"{len(academy.docs)} pages"))
    for s in academy.shelves:
        shelf.append(_card(f"academy/{s.id}/index.html", s.id, s.title, s.summary, f"{len(s.pages)} pages", tags=s.tags))
    if shelf:
        out.append('<section class="library" aria-labelledby="shelf-title"><div class="library__bar">'
                   '<h2 id="shelf-title" class="section-title">Docs and reference</h2></div>'
                   f'<div class="track-grid">{"".join(shelf)}</div></section>')
    return "\n".join(out)


def build_academy_catalog(academy: Academy) -> dict[str, Any]:
    """The generated ``academy/index.json`` the web app reads (titles, keys and links only)."""
    def entry(page: AcademyPage) -> dict[str, Any]:
        doc = render_markdown(page.body, extended=True, skip_title=False)
        return {"key": page.key, "title": page.title, "summary": page.summary, "group": page.group,
                "outline": page.outline, "url": page.path, "tags": page.tags,
                "headings": [h.text for h in doc.headings if h.level == 2][:20]}

    schools: list[str] = []
    for track in academy.tracks:
        if track.school not in schools:
            schools.append(track.school)
    return {
        "schema": ACADEMY_INDEX_SCHEMA,
        "schools": schools,
        "tracks": [{"id": t.id, "title": t.title, "summary": t.summary, "school": t.school, "project": t.project, "tags": t.tags,
                    "url": f"academy/{t.id}/index.html", "lessons": [entry(p) for p in t.lessons]}
                   for t in academy.tracks],
        "docs": [entry(p) for p in academy.docs],
        "shelves": [{"id": s.id, "title": s.title, "summary": s.summary, "url": f"academy/{s.id}/index.html", "tags": s.tags,
                     "pages": [entry(p) for p in s.pages]} for s in academy.shelves],
    }


def build_academy_search(academy: Academy) -> dict[str, Any]:
    """The generated ``academy/search.json``: the text of every page, one entry per ``##`` section.

    ``pages`` is a list of ``[key, sections]``, and each section is ``[anchor, heading, prose, code]``:
    ``prose`` is the section's text without Markdown marks, and ``code`` the distinct names in its code
    blocks (code is long and repetitive, so only its names are searchable, each in the first section of the
    page that has it, and only when the page's prose and headings don't have it already: a search finds the
    page by those). Titles and links come from
    ``academy/index.json``, joined on ``key``.
    """
    pages = []
    for page in academy.pages():
        doc = render_markdown(page.body, extended=True, skip_title=False)
        seen: set[str] = set()
        prose = "\n".join(f"{section.title}\n{section.text}" for section in doc.sections).lower()
        sections = []
        for section in doc.sections:
            names = [name for name in section.code.split() if name not in seen and name.lower() not in prose]
            seen.update(names)
            sections.append([section.anchor, section.title, section.text, " ".join(names)])
        pages.append([page.key, sections])
    index = {"schema": ACADEMY_SEARCH_SCHEMA, "pages": pages}
    size = len(json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if size > MAX_SEARCH_BYTES:
        raise SearchIndexError(f"The full-text index would be {size // 1024} KB; the limit is {MAX_SEARCH_BYTES // 1024} KB.",
                               details={"bytes": size, "limit": MAX_SEARCH_BYTES})
    return index
