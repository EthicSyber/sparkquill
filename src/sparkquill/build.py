"""Build the website into ``_site/``: the only thing GitHub Pages publishes.

The build refuses to produce output when anything is wrong, and reports every
problem at once:

* every file in ``decks/`` must be a valid ``sparkquill.deck/1`` deck named
  ``<id>.json`` (nothing else is allowed there), and every file in ``labs/``
  a valid ``sparkquill.lab/1`` Terminal Lab named the same way,
* every file in ``exams/`` must be a valid ``sparkquill.exam/1`` topic list whose
  questions and labs exist (see :mod:`sparkquill.exams`),
* every file in ``achievements/`` must be a valid ``sparkquill.achievements/1`` set that names
  only things that exist (see :mod:`sparkquill.achievements`),
* every file in ``academy/`` must be a valid lesson, track or page (see
  :mod:`sparkquill.academy`), and every link in a lesson must resolve,
* every HTML page (including the generated Academy and docs pages) needs a Content
  Security Policy, a title and a viewport, must not use inline scripts or
  styles (except the hash-pinned 404 page), and must only link to files that
  exist. ``runner.html``, the sandboxed page that runs lesson examples, is the
  one page allowed inline code, and only with exactly :data:`RUNNER_CSP`;
  ``sql.html`` (the SQL console) and ``data.html`` (the data dashboard, which opens
  SQLite files) must use exactly :data:`SQL_CONSOLE_CSP`,
* the SQL console's exercises must be well formed and every model solution must
  run on the shop database (see :mod:`sparkquill.sqlconsole`),
* the data dashboard's practice files must match their list, and every question
  must be complete (see :mod:`sparkquill.datasamples`),
* JavaScript must not use HTML-injection sinks,
* in the SparkQuill repository, the version in ``pyproject``/``__init__``, ``package.json`` and the web app agree.

Output: the web app, canonical deck and lab files, the exam topics, generated ``decks/index.json``,
``labs/index.json``, ``exams/index.json`` and ``achievements/index.json``, both JSON Schemas, ``api.html`` filled in from
``docs/PYTHON.md`` (see :func:`render_api_page`), the guides and references in ``docs/`` (see :mod:`sparkquill.docpages`), the Academy (one page per
lesson, ``academy/index.json``, the full-text ``academy/search.json`` and the track cards in ``academy.html``), and
``offline.json`` (what a browser downloads for offline use, see :mod:`sparkquill.offline`) and
``build-info.json`` with a SHA-256 for every file. Script and stylesheet addresses
carry a hash of the code (see :func:`stamp_assets`), and a page names all its scripts in its head (see :func:`preload_modules`).
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import posixpath
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import __version__
from .academy import (Academy, build_academy_catalog, build_academy_search, deck_guides, lab_guides, load_academy,
                      render_academy_home, render_site_pages)
from .achievements import Subjects, check_achievements
from .catalog import build_catalog
from .datasamples import check_data_samples
from .docpages import contents, render_doc_pages, site_link
from .errors import BuildError, SparkQuillError
from .exams import build_exam_catalog, check_exams
from .files import IMAGES_FOLDER, dumps_deck, load_decks_dir, write_text_atomic
from .labs import build_lab_catalog, dumps_lab, load_labs_dir
from .mdhtml import render_markdown
from .offline import offline_list
from .speedrun import check_ladders
from .sqlconsole import check_sql_exercises
from .tags import EXAMS

MARKER = ".sparkquill-build"
WEB_SUFFIXES = {".html", ".css", ".js", ".svg", ".png", ".ico", ".webmanifest", ".txt", ".woff2",
                ".json", ".sql", ".wasm"}
#: Practice files for the data dashboard. These types are allowed in ``assets/data/`` and nowhere else.
DATA_SUFFIXES = {".csv", ".db", ".gz", ".json", ".jsonl", ".log", ".parquet", ".xlsx", ".xml"}
BANNED_JS = re.compile(r"\.innerHTML\s*=|\.outerHTML\s*=|insertAdjacentHTML|document\.write|\beval\(|new Function\(")
CSP_META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"')
API_SLOTS = ("api-toc", "api-body")
ACADEMY_SLOT = "academy-tracks"
#: The only CSP allowed to contain 'unsafe-inline': the sandboxed page that runs lesson examples.
#: Inline code there runs in an opaque-origin frame with no network, no storage and no access to the site.
RUNNER_CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; "
              "img-src data: blob:; media-src data: blob:; font-src data:; connect-src 'none'; "
              "object-src 'none'; base-uri 'none'; form-action 'none'")
#: The SQL console and the data dashboard run SQLite compiled to WebAssembly (vendored sql.js). Compiling WebAssembly needs
#: 'wasm-unsafe-eval', which allows WebAssembly only: JavaScript eval stays blocked. No inline code.
SQL_CONSOLE_CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; "
                   "img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; "
                   "base-uri 'self'; form-action 'self'")
#: The page that opens shared decks may read public files and Gists on GitHub. No other page may reach another origin.
SHARED_CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
              "connect-src 'self' https://raw.githubusercontent.com https://gist.githubusercontent.com https://api.github.com; "
              "object-src 'none'; base-uri 'self'; form-action 'self'")


@dataclass
class Project:
    """Where things live. Defaults match the repository layout."""

    root: Path
    web: Path = field(init=False)
    decks: Path = field(init=False)
    schema: Path = field(init=False)
    labs: Path = field(init=False)
    lab_schema: Path = field(init=False)
    exams: Path = field(init=False)
    achievements: Path = field(init=False)
    docs: Path = field(init=False)
    python_docs: Path = field(init=False)
    academy: Path = field(init=False)

    def __post_init__(self) -> None:
        self.root = Path(self.root).resolve()
        self.web = self.root / "web"
        self.decks = self.root / "decks"
        self.schema = self.root / "schema" / "deck.schema.json"
        self.labs = self.root / "labs"
        self.lab_schema = self.root / "schema" / "lab.schema.json"
        self.exams = self.root / "exams"
        self.achievements = self.root / "achievements"
        self.docs = self.root / "docs"
        self.python_docs = self.docs / "PYTHON.md"
        self.academy = self.root / "academy"

    @classmethod
    def find(cls, start: str | Path = ".") -> "Project":
        """Walk up from ``start`` to the folder holding web/ and decks/."""
        here = Path(start).resolve()
        for candidate in (here, *here.parents):
            if (candidate / "web").is_dir() and (candidate / "decks").is_dir():
                return cls(candidate)
        raise BuildError(f"No SparkQuill project found at or above {here}.",
                         hint="Run this in your site's folder (the one with web/ and decks/), or start a new site with: sparkquill init FOLDER")


@dataclass
class BuildReport:
    out: Path
    decks: int
    questions: int
    files: int
    problems: list[str] = field(default_factory=list)
    labs: int = 0
    lessons: int = 0


def site_setting(project: Project, script: str, name: str) -> str | None:
    """The text of ``export const <name> = '…'`` in one of the site's scripts, or None."""
    path = project.web / "assets" / "js" / script
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    m = re.search(rf"^export const {name} = (?:'((?:[^'\\\n]|\\.)*)'|(\"(?:[^\"\\\n]|\\.)*\"));$", text, re.M)
    if not m:
        return None
    return json.loads(m.group(2)) if m.group(2) else re.sub(r"\\(.)", r"\1", m.group(1))


def check_labs(project: Project) -> tuple[list[str], list[dict[str, Any]]]:
    """Return ``(problems, labs)`` for ``labs/`` (an absent folder means no labs)."""
    problems: list[str] = []
    report = load_labs_dir(project.labs)
    for path, err in report.errors:
        msg = err.user_message if isinstance(err, SparkQuillError) else str(err)
        problems.append(f"labs/{path.name}: {msg}")
    labs = [lab for _, lab in report.labs]
    if labs and not project.lab_schema.is_file():
        problems.append("schema/lab.schema.json is missing")
    return problems, labs


@dataclass
class AcademyBuild:
    """The checked Academy and its generated pages (site path -> HTML)."""

    academy: Academy
    pages: dict[str, str] = field(default_factory=dict)


def check_academy(project: Project, decks: list[Any], labs: list[dict[str, Any]]) -> tuple[list[str], AcademyBuild]:
    """Return ``(problems, AcademyBuild)`` for ``academy/`` (an absent folder means no Academy)."""
    report = load_academy(project.academy, deck_ids=[d.id for d in decks], lab_ids=[lab["id"] for lab in labs])
    problems = list(report.problems)
    result = AcademyBuild(report.academy)
    template = project.web / "academy.html"
    if not any(report.academy.pages()):
        return problems, result
    if not template.is_file():
        return problems + ["web/academy.html is missing (the Academy pages copy its header and footer)"], result
    try:
        pages, render_problems = render_site_pages(
            report.academy, template.read_text(encoding="utf-8"),
            deck_titles={d.id: d.title for d in decks}, lab_titles={lab["id"]: lab["title"] for lab in labs},
            deck_categories={d.id: {q.category for q in d.questions if q.category} for d in decks},
            site_name=site_setting(project, "core/site.js", "SITE_NAME") or "SparkQuill")
    except SparkQuillError as err:
        return problems + [err.user_message], result
    problems.extend(render_problems)
    result.pages = pages
    return problems, result


#: Largest picture a question may have, in bytes.
MAX_IMAGE_BYTES = 200_000
_SVG_REFUSED = re.compile(r"<\s*(script|foreignObject|style|image|a|use|iframe)\b|\son\w+\s*=|(?:href|src)\s*=|url\(|<!ENTITY|javascript:", re.I)


def check_images(folder: Path, decks: list[Any]) -> list[str]:
    """Problems with the pictures of questions: missing, unused, too large, or an SVG with more than shapes and text."""
    used = {q.image: f"{deck.id}/{q.id}" for deck in decks for q in deck.questions if q.image}
    have = {p.name: p for p in sorted(folder.iterdir())} if folder.is_dir() else {}
    problems = [f"decks/images/{name}: missing, but question {where} shows it" for name, where in sorted(used.items())
                if name not in have]
    for name, path in have.items():
        where = f"decks/images/{name}"
        if name not in used:
            problems.append(f"{where}: no question shows it")
        elif path.stat().st_size > MAX_IMAGE_BYTES:
            problems.append(f"{where}: larger than {MAX_IMAGE_BYTES // 1000} kB")
        elif path.suffix == ".svg":
            text = path.read_text(encoding="utf-8")
            if not text.startswith("<svg ") or "viewBox=" not in text.split(">", 1)[0]:
                problems.append(f"{where}: must start with an <svg> tag that has a viewBox")
            if _SVG_REFUSED.search(text):
                problems.append(f"{where}: may hold only shapes and text (no scripts, styles, links or outside files)")
    return problems


def achievement_index(project: Project, decks: list[Any], labs: list[dict[str, Any]], academy: Academy) -> tuple[list[str], dict[str, Any]]:
    """``(problems, index)`` for ``achievements/`` (an absent folder means no achievements)."""
    def read(*parts: str) -> dict[str, Any]:
        path = project.web.joinpath("assets", *parts)
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    subjects = Subjects(
        lessons={page.key: (page.title, page.path) for page in academy.pages() if not page.outline},
        tracks={t.id: (t.title, [page.key for page in t.lessons if not page.outline]) for t in academy.tracks},
        labs={lab["id"]: lab["title"] for lab in labs},
        decks={d.id: (d.title, len(d)) for d in decks},
        exams={e["id"]: {**e, "name": EXAMS[e["id"]][0]} for e in check_exams(project.exams, decks, labs)[1]},
        sql={e["id"]: e["title"] for e in read("sql", "exercises.json").get("exercises", [])},
        data={s["id"]: (s["title"], [q["id"] for q in s["questions"]]) for s in read("data", "catalog.json").get("samples", [])},
        speedruns={ladder["id"]: (ladder["title"], len(ladder["rungs"])) for ladder in read("speedrun", "ladders.json").get("ladders", [])})
    return check_achievements(project.achievements, subjects)


def check_project(project: Project) -> tuple[list[str], list[Any]]:
    """Return ``(problems, decks)`` without writing anything. Labs are checked too (see :func:`check_labs`)."""
    problems: list[str] = []

    report = load_decks_dir(project.decks)
    for path, err in report.errors:
        msg = err.user_message if isinstance(err, SparkQuillError) else str(err)
        problems.append(f"decks/{path.name}: {msg}")
    decks = [d for _, d in report.decks]
    if not decks and not report.errors:
        problems.append("decks/: there are no decks to publish")

    if not report.errors:  # a broken deck would make its pictures look unused
        problems.extend(check_images(project.decks / IMAGES_FOLDER, decks))

    if not project.schema.is_file():
        problems.append("schema/deck.schema.json is missing")
    lab_problems, labs = check_labs(project)
    problems.extend(lab_problems)

    if not project.web.is_dir():
        problems.append("web/ is missing")
        return problems, decks

    academy_problems, academy = check_academy(project, decks, labs)
    problems.extend(academy_problems)
    if not report.errors and not lab_problems and not academy_problems:  # a broken file would make its names look missing
        guides = {f"{shelf.id}/{page.slug}": page.decks for shelf in academy.academy.shelves for page in shelf.pages}
        problems.extend(check_exams(project.exams, decks, labs, guides)[0])
    site = {f.relative_to(project.web).as_posix() for f in project.web.rglob("*") if f.is_file()} | set(academy.pages)
    doc_problems, doc_pages, pictures = check_docs(project)
    problems.extend(doc_problems)
    site |= {*doc_pages, *pictures}
    for rel, text in (*academy.pages.items(), *doc_pages.items()):
        problems.extend(_check_html_text(text, rel, site))

    for f in sorted(project.web.rglob("*")):
        rel = f.relative_to(project.web).as_posix()
        if f.is_dir():
            continue
        allowed = DATA_SUFFIXES if rel.startswith("assets/data/") else WEB_SUFFIXES
        if f.name.startswith(".") or f.suffix not in allowed:
            problems.append(f"web/{rel}: file type not allowed in the site")
        elif f.suffix == ".html":
            problems.extend(_check_html_text(f.read_text(encoding="utf-8"), rel, site))
        elif f.suffix == ".js":
            text = f.read_text(encoding="utf-8")
            if BANNED_JS.search(text):
                problems.append(f"web/{rel}: uses an HTML-injection sink (innerHTML, eval, …)")
            for spec in re.findall(r"from '(\.[^']+)'", text):
                if not (f.parent / spec).resolve().is_file():
                    problems.append(f"web/{rel}: imports missing module {spec}")

    api = project.web / "api.html"
    if api.is_file():
        text = api.read_text(encoding="utf-8")
        for slot in API_SLOTS:
            if text.count(f"<!-- sparkquill:{slot} -->") != 1 or text.count(f"<!-- /sparkquill:{slot} -->") != 1:
                problems.append(f"web/api.html: needs one <!-- sparkquill:{slot} --> … <!-- /sparkquill:{slot} --> block")

    page = project.web / "academy.html"
    if page.is_file():
        text = page.read_text(encoding="utf-8")
        if (text.count(f"<!-- sparkquill:{ACADEMY_SLOT} -->") != 1
                or text.count(f"<!-- /sparkquill:{ACADEMY_SLOT} -->") != 1):
            problems.append(f"web/academy.html: needs one <!-- sparkquill:{ACADEMY_SLOT} --> … "
                            f"<!-- /sparkquill:{ACADEMY_SLOT} --> block")

    exercises = project.web / "assets" / "sql" / "exercises.json"
    if exercises.is_file():
        reference = {page.slug for page in academy.academy.pages() if page.section == "sql-reference"}
        problems.extend(check_sql_exercises(exercises, exercises.with_name("shop.sql"), reference or None))

    ladders = project.web / "assets" / "speedrun" / "ladders.json"
    if ladders.is_file():
        problems.extend(check_ladders(ladders))

    if (project.web / "assets" / "data").is_dir():
        problems.extend(check_data_samples(project.web / "assets" / "data"))

    if not problems and not report.errors:  # a broken file elsewhere would make its names look missing
        problems.extend(achievement_index(project, decks, labs, academy.academy)[0])

    problems.extend(_check_versions(project))
    return problems, decks


def _fill(template: str, slot: str, content: str) -> str:
    start, end = f"<!-- sparkquill:{slot} -->", f"<!-- /sparkquill:{slot} -->"
    a, b = template.find(start), template.find(end)
    if a < 0 or b < a:
        raise BuildError(f"The page has no {start} … {end} block.")
    return template[:a] + start + "\n" + content + "\n" + template[b:]


def render_api_page(template: str, markdown: str, map_link: Callable[[str], str | None] | None = None) -> str:
    """Fill ``api.html`` with the Python reference: a contents list (h2 and h3) and the rendered document."""
    doc = render_markdown(markdown, map_link=map_link)
    return _fill(_fill(template, "api-toc", contents(doc)), "api-body", doc.html)


def check_docs(project: Project) -> tuple[list[str], dict[str, str], dict[str, Path]]:
    """``(problems, pages, pictures)`` for ``docs/``, by their path in the site (no ``web/docs.html`` means no docs pages)."""
    template = project.web / "docs.html"
    if not template.is_file():
        return [], {}, {}
    try:
        return render_doc_pages(project.docs, template.read_text(encoding="utf-8"),
                                site_setting(project, "core/site.js", "SITE_NAME") or "SparkQuill")
    except SparkQuillError as err:
        return [err.user_message], {}, {}


def _check_html_text(html: str, rel: str, site: set[str]) -> list[str]:
    """Check one page. ``rel`` is its path in the site and ``site`` every file the site will hold."""
    problems = []
    where = rel if rel.startswith(("academy/", "docs/")) else f"web/{rel}"
    csp = CSP_META.search(html)
    if not csp:
        problems.append(f"{where}: missing Content-Security-Policy")
    elif rel == "runner.html":
        if csp.group(1) != RUNNER_CSP:
            problems.append(f"{where}: the runner page must use exactly RUNNER_CSP (see sparkquill.build)")
    elif rel in ("sql.html", "data.html"):
        if csp.group(1) != SQL_CONSOLE_CSP:
            name = "SQL console" if rel == "sql.html" else "data dashboard"
            problems.append(f"{where}: the {name} must use exactly SQL_CONSOLE_CSP (see sparkquill.build)")
    elif rel == "shared.html":
        if csp.group(1) != SHARED_CSP:
            problems.append(f"{where}: the page for shared decks must use exactly SHARED_CSP (see sparkquill.build)")
    elif re.search(r"https?:|//|\*", csp.group(1)):
        problems.append(f"{where}: CSP must not allow another origin")
    elif "unsafe-inline" in csp.group(1) or "unsafe-eval" in csp.group(1):
        problems.append(f"{where}: CSP must not allow unsafe-inline or unsafe-eval")
    for needed, label in ((r'<html lang="[a-z-]+">', "lang"), (r"<title>[^<]+</title>", "title"),
                          (r'name="viewport"', "viewport")):
        if not re.search(needed, html):
            problems.append(f"{where}: missing {label}")
    markup = re.sub(r"<(pre|code)\b[^>]*>.*?</\1>", "", html, flags=re.S)  # code samples are text, not markup
    if re.search(r'<[a-zA-Z][^<>]*\sstyle="', markup):
        problems.append(f"{where}: inline style attribute (blocked by CSP)")
    inline = re.findall(r"<(script|style)>(.*?)</\1>", html, re.S)
    for tag, body in inline:
        digest = "'sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() + "'"
        if not csp or digest not in csp.group(1):
            problems.append(f"{where}: inline <{tag}> is not pinned by a CSP hash (expected {digest})")
    if rel != "404.html":  # 404 is self-contained; it is served at any depth
        base = posixpath.dirname(rel)
        for ref in re.findall(r'(?:href|src)="([^"#?]+)', markup):
            if re.match(r"^(https?:|mailto:)", ref):
                continue
            target = posixpath.normpath(posixpath.join(base, ref))
            if target.startswith(("decks/", "labs/", "exams/", "achievements/")) or target == "academy/index.json":
                continue
            if ref.endswith("/") or target == ".":
                target = posixpath.join(target, "index.html") if target != "." else "index.html"
            if target.startswith("..") or target not in site:
                problems.append(f"{where}: links to missing {ref}")
    return problems


def _check_versions(project: Project) -> list[str]:
    """In the SparkQuill repository, every version must be the package's. A site made with ``sparkquill init`` keeps
    the version of the web app it started with, so a newer package can still build it."""
    pkg = project.root / "package.json"
    package = json.loads(pkg.read_text(encoding="utf-8")) if pkg.is_file() else {}
    if package.get("name") != "sparkquill":
        return []
    problems = []
    shell = project.web / "assets" / "js" / "ui" / "shell.js"
    if shell.is_file():
        m = re.search(r"export const VERSION = '([^']+)'", shell.read_text(encoding="utf-8"))
        if not m or m.group(1) != __version__:
            problems.append(f"web/assets/js/ui/shell.js: VERSION should be {__version__}")
    if package.get("version") != __version__:
        problems.append(f"package.json: version {package.get('version')} should be {__version__}")
    for page in sorted(project.web.glob("*.html")):
        m = re.search(r"<span data-version>v([^<]+)</span>", page.read_text(encoding="utf-8"))
        if m and m.group(1) != __version__:
            problems.append(f"web/{page.name}: footer says v{m.group(1)}, expected v{__version__}")
    return problems


#: A script or stylesheet named by a page, and a script named by another script's import.
ASSET_LINK = re.compile(r'((?:src|href)="(?:\.\./)*assets/(?:js|css)/[^"?#]+)(")')
JS_IMPORT = re.compile(r"""((?:\bfrom|\bimport)\s*\(?\s*(['"])\.{1,2}/[^'"?#\n]+\.js)(\2)""")


#: The script of a page, and a static import at the start of a line (``import()`` loads later, so it doesn't count).
PAGE_MODULE = re.compile(r'^([ \t]*)<script type="module" src="(assets/js/[^"?#]+)"></script>\n', re.MULTILINE)
STATIC_IMPORT = re.compile(r"""^(?:import|export)\b(?:[^'";()]*\bfrom)?\s*(['"])(\.{1,2}/[^'"?#\n]+\.js)\1;""", re.MULTILINE)


def module_graph(out_dir: Path, script: str) -> list[str]:
    """Every script that ``script`` needs before it can run, nearest first, without ``script`` itself."""
    found = [script]
    for name in found:  # grows while it is read
        for _, target in STATIC_IMPORT.findall((out_dir / name).read_text(encoding="utf-8")):
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
            if path not in found and (out_dir / path).is_file():
                found.append(path)
    return found[1:]


def preload_modules(out_dir: Path) -> None:
    """Name every script a page needs in its head, so the browser fetches them all at once.

    Without this it finds the imports of a script only after that script has arrived, and a page
    waits for one trip to the server per level of imports. Lesson pages show their text without
    any script, so only the pages at the top of the site get the list.
    """
    for page in sorted(out_dir.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        match = PAGE_MODULE.search(text)
        if match and (out_dir / match[2]).is_file():
            links = "".join(f'{match[1]}<link rel="modulepreload" href="{name}">\n' for name in module_graph(out_dir, match[2]))
            write_text_atomic(page, text[:match.end()] + links + text[match.end():])


def stamp_assets(out_dir: Path) -> str:
    """Add ``?v=<hash>`` to every script and stylesheet address in the built site, and return the hash.

    GitHub Pages lets a browser keep each file for ten minutes. Without the stamp, a browser that
    visited just before a deploy mixes old scripts with new ones, and a new script that imports a
    name the old one doesn't have stops the whole page. The hash covers every script and
    stylesheet, so any change gives all of them new addresses and a page only loads its own set.
    """
    assets = out_dir / "assets"
    code = sorted(p for kind in ("js", "css") for p in (assets / kind).rglob("*") if p.suffix in (".js", ".css"))
    digest = hashlib.sha256()
    for path in code:
        digest.update(path.relative_to(out_dir).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    stamp = digest.hexdigest()[:12]
    for path in code:
        if path.suffix == ".js":
            _rewrite(path, JS_IMPORT, rf"\g<1>?v={stamp}\g<3>")
    for path in sorted(out_dir.rglob("*.html")):
        _rewrite(path, ASSET_LINK, rf"\g<1>?v={stamp}\g<2>")
    return stamp


def _rewrite(path: Path, pattern: re.Pattern[str], new: str) -> None:
    text = path.read_text(encoding="utf-8")
    changed = pattern.sub(new, text)
    if changed != text:
        write_text_atomic(path, changed)


def _clean(out: Path) -> None:
    if out.exists():
        if not out.is_dir():
            raise BuildError(f"{out} exists and is not a folder.")
        if any(out.iterdir()) and not (out / MARKER).exists():
            raise BuildError(f"Refusing to empty {out}: it was not made by sparkquill build.",
                             hint="Choose an empty or new folder with --out.")
        shutil.rmtree(out)
    out.mkdir(parents=True)


def build(project: Project, out: str | Path | None = None) -> BuildReport:
    """Check everything, then write the site. Raises BuildError listing every problem."""
    problems, decks = check_project(project)
    if problems:
        raise BuildError(f"Build stopped: {len(problems)} problem(s).", details={"problems": problems},
                         hint="Fix them and run sparkquill build again.")
    labs = check_labs(project)[1]
    _, academy = check_academy(project, decks, labs)
    out_dir = Path(out) if out else project.root / "_site"
    out_dir = out_dir.resolve()
    if out_dir in (project.root, project.web, project.decks) or project.root.is_relative_to(out_dir):
        raise BuildError(f"Refusing to build into {out_dir}.")
    _clean(out_dir)

    shutil.copytree(project.web, out_dir, dirs_exist_ok=True)
    api = out_dir / "api.html"
    if api.is_file() and project.python_docs.is_file():
        write_text_atomic(api, render_api_page(api.read_text(encoding="utf-8"),
                                               project.python_docs.read_text(encoding="utf-8"),
                                               site_link(project.docs, "")))
    _, doc_pages, pictures = check_docs(project)
    for rel, text in doc_pages.items():
        write_text_atomic(out_dir / rel, text)
    for rel, picture in pictures.items():
        (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(picture, out_dir / rel)
    home = out_dir / "academy.html"
    if home.is_file():
        write_text_atomic(home, _fill(home.read_text(encoding="utf-8"), ACADEMY_SLOT,
                                      render_academy_home(academy.academy)))
    for rel, text in academy.pages.items():
        write_text_atomic(out_dir / rel, text)
    lessons = sum(1 for _ in academy.academy.pages())
    if lessons:
        write_text_atomic(out_dir / "academy" / "index.json",
                          json.dumps(build_academy_catalog(academy.academy), indent=2, ensure_ascii=False) + "\n")
        write_text_atomic(out_dir / "academy" / "search.json",
                          json.dumps(build_academy_search(academy.academy), ensure_ascii=False, separators=(",", ":")) + "\n")
    for deck in decks:
        write_text_atomic(out_dir / "decks" / f"{deck.id}.json", dumps_deck(deck))
    for name in sorted({q.image for deck in decks for q in deck.questions if q.image}):
        (out_dir / "decks" / IMAGES_FOLDER).mkdir(exist_ok=True)
        shutil.copy2(project.decks / IMAGES_FOLDER / name, out_dir / "decks" / IMAGES_FOLDER / name)
    write_text_atomic(out_dir / "decks" / "index.json",
                      json.dumps(build_catalog(decks, deck_guides(academy.academy)), indent=2, ensure_ascii=False) + "\n")
    for lab in labs:
        write_text_atomic(out_dir / "labs" / f"{lab['id']}.json", dumps_lab(lab))
    write_text_atomic(out_dir / "labs" / "index.json",
                      json.dumps(build_lab_catalog(labs, lab_guides(academy.academy)), indent=2, ensure_ascii=False) + "\n")
    exams = check_exams(project.exams, decks, labs)[1]
    for exam in exams:
        write_text_atomic(out_dir / "exams" / f"{exam['id']}.json", json.dumps(exam, ensure_ascii=False, separators=(",", ":")) + "\n")
    write_text_atomic(out_dir / "exams" / "index.json", json.dumps(build_exam_catalog(exams), indent=2, ensure_ascii=False) + "\n")
    write_text_atomic(out_dir / "achievements" / "index.json",
                      json.dumps(achievement_index(project, decks, labs, academy.academy)[1], ensure_ascii=False, separators=(",", ":")) + "\n")
    (out_dir / "schema").mkdir(exist_ok=True)
    shutil.copy2(project.schema, out_dir / "schema" / "deck.schema.json")
    if project.lab_schema.is_file():
        shutil.copy2(project.lab_schema, out_dir / "schema" / "lab.schema.json")
    preload_modules(out_dir)
    stamp = stamp_assets(out_dir)
    write_text_atomic(out_dir / "offline.json", json.dumps(offline_list(out_dir, site_setting(project, "ui/shell.js", "VERSION") or __version__, stamp), separators=(",", ":")) + "\n")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    (out_dir / MARKER).write_text(f"sparkquill {__version__}\n", encoding="utf-8")

    files = {}
    for f in sorted(out_dir.rglob("*")):
        if f.is_file() and f.name not in (MARKER, "build-info.json"):
            files[f.relative_to(out_dir).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    info = {
        "name": "sparkquill",
        "version": __version__,
        "decks": len(decks),
        "questions": sum(len(d) for d in decks),
        "labs": len(labs),
        "lessons": lessons,
        "files": files,
    }
    write_text_atomic(out_dir / "build-info.json", json.dumps(info, indent=2) + "\n")
    return BuildReport(out_dir, len(decks), info["questions"], len(files) + 1, labs=len(labs), lessons=lessons)
