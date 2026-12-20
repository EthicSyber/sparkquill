"""Build the website into ``_site/``: the only thing GitHub Pages publishes.

The build refuses to produce output when anything is wrong, and reports every
problem at once:

* every file in ``decks/`` must be a valid ``sparkquill.deck/1`` deck named
  ``<id>.json`` (nothing else is allowed there), and every file in ``labs/``
  a valid ``sparkquill.lab/1`` Terminal Lab named the same way,
* every HTML page needs a Content Security Policy, a title and a viewport,
  must not use inline scripts or styles (except the hash-pinned 404 page), and
  must only link to files that exist,
* JavaScript must not use HTML-injection sinks,
* the version in ``pyproject``/``__init__``, ``package.json`` and the web app agree.

Output: the web app, canonical deck and lab files, generated ``decks/index.json``
and ``labs/index.json``, both JSON Schemas, ``api.html`` filled in from
``docs/PYTHON.md`` (see :func:`render_api_page`), and ``build-info.json`` with a
SHA-256 for every file.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import __version__
from .catalog import build_catalog
from .errors import BuildError, SparkQuillError
from .files import dumps_deck, load_decks_dir, write_text_atomic
from .labs import build_lab_catalog, dumps_lab, load_labs_dir
from .mdhtml import render_markdown

MARKER = ".sparkquill-build"
WEB_SUFFIXES = {".html", ".css", ".js", ".svg", ".png", ".ico", ".webmanifest", ".txt", ".woff2"}
BANNED_JS = re.compile(r"\.innerHTML\s*=|\.outerHTML\s*=|insertAdjacentHTML|document\.write|\beval\(|new Function\(")
CSP_META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"')
API_SLOTS = ("api-toc", "api-body")


@dataclass
class Project:
    """Where things live. Defaults match the repository layout."""

    root: Path
    web: Path = field(init=False)
    decks: Path = field(init=False)
    schema: Path = field(init=False)
    labs: Path = field(init=False)
    lab_schema: Path = field(init=False)
    python_docs: Path = field(init=False)

    def __post_init__(self) -> None:
        self.root = Path(self.root).resolve()
        self.web = self.root / "web"
        self.decks = self.root / "decks"
        self.schema = self.root / "schema" / "deck.schema.json"
        self.labs = self.root / "labs"
        self.lab_schema = self.root / "schema" / "lab.schema.json"
        self.python_docs = self.root / "docs" / "PYTHON.md"

    @classmethod
    def find(cls, start: str | Path = ".") -> "Project":
        """Walk up from ``start`` to the folder holding web/ and decks/."""
        here = Path(start).resolve()
        for candidate in (here, *here.parents):
            if (candidate / "web").is_dir() and (candidate / "decks").is_dir():
                return cls(candidate)
        raise BuildError(f"No SparkQuill project found at or above {here}.",
                         hint="Run this inside the repository (the folder with web/ and decks/).")


@dataclass
class BuildReport:
    out: Path
    decks: int
    questions: int
    files: int
    problems: list[str] = field(default_factory=list)
    labs: int = 0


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

    if not project.schema.is_file():
        problems.append("schema/deck.schema.json is missing")
    problems.extend(check_labs(project)[0])

    if not project.web.is_dir():
        problems.append("web/ is missing")
        return problems, decks

    for f in sorted(project.web.rglob("*")):
        rel = f.relative_to(project.web).as_posix()
        if f.is_dir():
            continue
        if f.name.startswith(".") or f.suffix not in WEB_SUFFIXES:
            problems.append(f"web/{rel}: file type not allowed in the site")
        elif f.suffix == ".html":
            problems.extend(_check_html(f, rel, project.web))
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

    problems.extend(_check_versions(project))
    return problems, decks


def _fill(template: str, slot: str, content: str) -> str:
    start, end = f"<!-- sparkquill:{slot} -->", f"<!-- /sparkquill:{slot} -->"
    a, b = template.find(start), template.find(end)
    if a < 0 or b < a:
        raise BuildError(f"api.html has no {start} … {end} block.")
    return template[:a] + start + "\n" + content + "\n" + template[b:]


def render_api_page(template: str, markdown: str) -> str:
    """Fill ``api.html`` with the Python reference: a contents list (h2 and h3) and the rendered document."""
    doc = render_markdown(markdown)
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
    toc = "<ul>" + "".join(items) + "</ul>"
    return _fill(_fill(template, "api-toc", toc), "api-body", doc.html)


def _check_html(path: Path, rel: str, web: Path) -> list[str]:
    problems = []
    html = path.read_text(encoding="utf-8")
    csp = CSP_META.search(html)
    if not csp:
        problems.append(f"web/{rel}: missing Content-Security-Policy")
    elif "unsafe-inline" in csp.group(1) or "unsafe-eval" in csp.group(1):
        problems.append(f"web/{rel}: CSP must not allow unsafe-inline or unsafe-eval")
    for needed, label in ((r'<html lang="[a-z-]+">', "lang"), (r"<title>[^<]+</title>", "title"),
                          (r'name="viewport"', "viewport")):
        if not re.search(needed, html):
            problems.append(f"web/{rel}: missing {label}")
    if re.search(r'\sstyle="', html):
        problems.append(f"web/{rel}: inline style attribute (blocked by CSP)")
    inline = re.findall(r"<(script|style)>(.*?)</\1>", html, re.S)
    for tag, body in inline:
        digest = "'sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() + "'"
        if not csp or digest not in csp.group(1):
            problems.append(f"web/{rel}: inline <{tag}> is not pinned by a CSP hash (expected {digest})")
    if rel != "404.html":  # 404 is self-contained; it is served at any depth
        for ref in re.findall(r'(?:href|src)="([^"#?]+)', html):
            if re.match(r"^(https?:|mailto:|\./$)", ref) or ref.startswith(("decks/", "labs/")):
                continue
            if not (path.parent / ref).resolve().exists():
                problems.append(f"web/{rel}: links to missing {ref}")
    return problems


def _check_versions(project: Project) -> list[str]:
    problems = []
    shell = project.web / "assets" / "js" / "ui" / "shell.js"
    if shell.is_file():
        m = re.search(r"export const VERSION = '([^']+)'", shell.read_text(encoding="utf-8"))
        if not m or m.group(1) != __version__:
            problems.append(f"web/assets/js/ui/shell.js: VERSION should be {__version__}")
    pkg = project.root / "package.json"
    if pkg.is_file():
        version = json.loads(pkg.read_text(encoding="utf-8")).get("version")
        if version != __version__:
            problems.append(f"package.json: version {version} should be {__version__}")
    for page in sorted(project.web.glob("*.html")):
        m = re.search(r"<span data-version>v([^<]+)</span>", page.read_text(encoding="utf-8"))
        if m and m.group(1) != __version__:
            problems.append(f"web/{page.name}: footer says v{m.group(1)}, expected v{__version__}")
    return problems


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
    out_dir = Path(out) if out else project.root / "_site"
    out_dir = out_dir.resolve()
    if out_dir in (project.root, project.web, project.decks) or project.root.is_relative_to(out_dir):
        raise BuildError(f"Refusing to build into {out_dir}.")
    _clean(out_dir)

    shutil.copytree(project.web, out_dir, dirs_exist_ok=True)
    api = out_dir / "api.html"
    if api.is_file() and project.python_docs.is_file():
        write_text_atomic(api, render_api_page(api.read_text(encoding="utf-8"),
                                               project.python_docs.read_text(encoding="utf-8")))
    for deck in decks:
        write_text_atomic(out_dir / "decks" / f"{deck.id}.json", dumps_deck(deck))
    write_text_atomic(out_dir / "decks" / "index.json",
                      json.dumps(build_catalog(decks), indent=2, ensure_ascii=False) + "\n")
    for lab in labs:
        write_text_atomic(out_dir / "labs" / f"{lab['id']}.json", dumps_lab(lab))
    write_text_atomic(out_dir / "labs" / "index.json",
                      json.dumps(build_lab_catalog(labs), indent=2, ensure_ascii=False) + "\n")
    (out_dir / "schema").mkdir(exist_ok=True)
    shutil.copy2(project.schema, out_dir / "schema" / "deck.schema.json")
    if project.lab_schema.is_file():
        shutil.copy2(project.lab_schema, out_dir / "schema" / "lab.schema.json")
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
        "files": files,
    }
    write_text_atomic(out_dir / "build-info.json", json.dumps(info, indent=2) + "\n")
    return BuildReport(out_dir, len(decks), info["questions"], len(files) + 1, labs=len(labs))
