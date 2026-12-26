"""Start a new site (``sparkquill init``): SparkQuill's code, with or without its content.

Two packages install this library, and both can start a site:

* ``sparkquill`` holds everything: the code and all of SparkQuill's decks, labs, lessons, exam topics
  and achievements. A new site starts with that content, or without it (``--no-data``).
* ``sparkquill-core`` holds the code only, so a new site always starts with one small example of each.

A site is a folder with the web app and its content, laid out like the SparkQuill repository, and
``sparkquill check``, ``build`` and ``serve`` work in it. :func:`create_site` gives it its own name and
storage, and takes out the links that belong to SparkQuill's author, except for the licence credit.
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from . import __version__
from .docpages import SOURCES
from .errors import BuildError, InvalidArgumentError, StorageError
from .schema import slugify

FULL_PACKAGE = "sparkquill"
CORE_PACKAGE = "sparkquill-core"
#: SparkQuill's content, by folder.
CONTENT = ("decks", "labs", "exams", "achievements", "academy")
#: The parts of ``web/`` that are content too: not in ``sparkquill-core``, and replaced by ``starter/web`` without data.
WEB_CONTENT = ("assets/data", "assets/sql/exercises.json", "assets/speedrun")
MAX_NAME = 40
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+")
_SOURCE = "https://github.com/EthicSyber/sparkquill"

#: Text about SparkQuill's own story, replaced on every new site: (file in web/, what to find, what to write).
_ABOUT_ANY_SITE = (
    ("about.html", r" It is built on my earlier QuizModel project, which included study notes for networking, and it is one static site",
     " It is one static site"),
    ("about.html", r" It used to be a separate app called CodingAcademy\.", ""),
    ("docs.html", r'\n *<section id="docs-project".*?</section>\n', ""),
)
#: Text about SparkQuill's content, replaced on a site that starts without it.
_ABOUT_CONTENT = (
    ("index.html", r'(?<=<p class="hero__lead">)[^<]+', "Quizzes, simulated terminal labs and lessons. Everything runs in your browser and you earn XP as you go."),
    ("index.html", r'(?<=<meta name="description" content=")[^"]+', "Quizzes, simulated terminal labs and lessons in the browser."),
    ("academy.html", r'(?<=<meta name="description" content=")[^"]+', "Lesson tracks, linked to quizzes and labs."),
    ("quizzes.html", r'(?<=<meta name="description" content=")[^"]+', "Every quiz deck on this site."),
    ("speedrun.html", r"(?<=before the clock runs out\.) Linux, Windows[^\"]+", ""),
    ("about.html", r"holds lesson tracks for [^<]+", "holds the lesson tracks."),
    ("docs.html", r'\n *<section id="docs-academy".*?</section>\n', ""),
    ("sql.html", r" The sample database is the one every example in the Academy's SQL reference uses\.", ""),
    ("assets/js/pages/terminal.js", r"\['Linux', 'Windows', 'PowerShell', 'Cisco IOS', 'Git'\]", "['Bash']"),
    ("assets/js/pages/terminal.js", r" Nine practice files hide an attack, a broken checkout and more to find\.", ""),
    ("app.webmanifest", r'(?<="description": ")[^"]+', "Quizzes, simulated terminal labs and lessons."),
)


@dataclass(frozen=True)
class NewSite:
    """What :func:`create_site` made."""

    folder: Path
    name: str
    data: bool
    package: str


def _part(name: str) -> Path | None:
    """A part of the package's data, or the same part of the repository in an editable install."""
    here = Path(__file__).resolve()
    for path in (here.parent / "data" / name, here.parents[2] / name):
        if path.exists():
            return path
    return None


def _need(name: str) -> Path:
    path = _part(name)
    if path is None:
        raise BuildError(f"This copy of SparkQuill has no {name}, so it can't start a site.",
                         hint="Install it again: pip install --force-reinstall --no-deps sparkquill-core")
    return path


def has_content() -> bool:
    """Whether SparkQuill's own decks, labs and lessons are installed (``sparkquill``, not ``sparkquill-core``)."""
    return all(_part(name) is not None for name in CONTENT)


def package_name() -> str:
    """The name to install this copy by."""
    return FULL_PACKAGE if has_content() else CORE_PACKAGE


def installed_twice() -> bool:
    """Whether both packages are installed. They share their files, so removing one breaks the other."""
    def there(name: str) -> bool:
        try:
            metadata.version(name)
        except metadata.PackageNotFoundError:
            return False
        return True

    return there(FULL_PACKAGE) and there(CORE_PACKAGE)


def _rewrite(path: Path, pattern: str, new: str) -> None:
    """Replace the one place where ``pattern`` matches. Anything else means the page and this module are out of step."""
    text, count = re.subn(pattern, lambda _: new, path.read_text(encoding="utf-8"), flags=re.S)
    if count != 1:
        raise BuildError(f"Could not prepare web/{path.name}: found {count} places instead of 1 for {pattern!r}.")
    path.write_text(text, encoding="utf-8", newline="\n")


def _own_page(text: str, name: str, repository: str | None) -> str:
    """A page of the web app with the site's own name and links."""
    # The menu and the footer: no links to SparkQuill's repository, package, author, changelog or issues.
    source = f"https://github.com/{repository}" if repository else None
    text = re.sub(r'\n *<li class="site-nav__icon-item"><a class="site-nav__external" href="https://pypi\.org/.*?</li>', "", text)
    text = re.sub(r'\n *<li><a class="site-nav__profile".*?</li>', "", text)
    text = re.sub(rf'\n *<a href="{re.escape(_SOURCE)}/blob/main/CHANGELOG\.md"[^\n]*', "", text)
    if source:
        text = text.replace(f'class="site-nav__external" href="{_SOURCE}"', f'class="site-nav__external" href="{source}"')
        text = text.replace(f'<a href="{_SOURCE}/issues"', f'<a href="{source}/issues"')
    else:
        text = re.sub(r'\n *<li class="site-nav__icon-item"><a class="site-nav__external" href="https://github\.com/.*?</li>', "", text)
        text = re.sub(rf'\n *<a href="{re.escape(_SOURCE)}/issues"[^\n]*', "", text)

    # The name, except where the text is about SparkQuill itself: its deck format, and the Python reference.
    shown = html.escape(name, quote=True)
    main = re.search(r"<main\b.*?</main>", text, re.S)
    keep = main.group(0) if main and "// import sparkquill" in main.group(0) else None
    if keep:
        text = text.replace(keep, "\0")
    text = text.replace("SPARKQUILL", html.escape(name.upper(), quote=True))
    text = re.sub(r"SparkQuill(?! deck (?:format|files))", lambda _: shown, text)
    if keep:
        text = text.replace("\0", keep)

    # The credit the MIT licence asks for.
    return re.sub(r'<span class="muted">MIT &copy; 2026 ', f'<span class="muted">Built with <a href="{_SOURCE}" rel="noopener">SparkQuill</a>, MIT &copy; 2026 ', text)


def _make_own(web: Path, name: str, repository: str | None, data: bool) -> None:
    for file, pattern, new in (*_ABOUT_ANY_SITE, *(() if data else _ABOUT_CONTENT)):
        _rewrite(web / file, pattern, new)
    for page in web.glob("*.html"):
        page.write_text(_own_page(page.read_text(encoding="utf-8"), name, repository), encoding="utf-8", newline="\n")

    manifest = web / "app.webmanifest"
    app = json.loads(manifest.read_text(encoding="utf-8"))
    app["name"] = app["short_name"] = name
    manifest.write_text(json.dumps(app, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # Sites on one address share the browser's storage, so each gets its own keys.
    keys = f"{slugify(name)}:v1:"
    site = web / "assets" / "js" / "core" / "site.js"
    for const, value in (("SITE_NAME", name), ("REPOSITORY", repository or ""), ("NAMESPACE", keys)):
        _rewrite(site, rf"(?<=export const {const} = )'[^'\n]*'(?=;)", json.dumps(value, ensure_ascii=False))
    _rewrite(web / "assets" / "js" / "ui" / "guard.js", r"(?<=')sparkquill:v1:(?=settings')", keys)


def _copy(source: Path, target: Path) -> None:
    if source.is_dir():
        shutil.copytree(source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def _fill(site: Path, name: str, repository: str | None, data: bool) -> None:
    starter = _need("starter")
    web = site / "web"
    _copy(_need("web"), web)
    if data:
        for folder in CONTENT:
            _copy(_need(folder), site / folder)
    else:
        for part in WEB_CONTENT:
            path = web / part
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
        for folder in (*CONTENT, "web"):
            if (starter / folder).is_dir():
                _copy(starter / folder, site / folder)
    _make_own(web, name, repository, data)

    for schema in ("deck.schema.json", "lab.schema.json"):
        _copy(_part(schema) or _need(f"schema/{schema}"), site / "schema" / schema)
    for source in SOURCES:
        _copy(_need(f"docs/{source}"), site / "docs" / source)
    _copy(_need("LICENSE"), site / "LICENSE-SPARKQUILL")
    _copy(starter / "gitignore", site / ".gitignore")
    for source, target in (("README.md", "README.md"), ("github-pages.yml", ".github/workflows/publish.yml")):
        text = (starter / source).read_text(encoding="utf-8")
        for key, value in (("{name}", name), ("{package}", package_name()), ("{version}", __version__)):
            text = text.replace(key, value)
        path = site / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def create_site(folder: str | os.PathLike[str], *, name: str | None = None, repository: str | None = None,
                data: bool | None = None) -> NewSite:
    """Write a new site into ``folder``, which must be new or empty (a fresh git repository is fine).

    ``name`` is shown on every page (default: made from the folder's name). ``repository`` is the site's
    own GitHub repository as ``owner/name``: the menu and "Report a problem" link to it. ``data`` says
    whether to start with SparkQuill's content (default: yes, when it is installed). Nothing is left
    behind when something goes wrong.
    """
    target = Path(folder).expanduser().resolve()
    title = name if name is not None else re.sub(r"[-_.\s]+", " ", target.name).strip().title()
    title = title.strip()
    if not title or len(title) > MAX_NAME or not title.isprintable():
        raise InvalidArgumentError(f"The name of a site must be 1 to {MAX_NAME} characters on one line.",
                                   hint='Give it one with --name "My site".')
    if repository is not None and not REPOSITORY.fullmatch(repository):
        raise InvalidArgumentError(f"{repository!r} is not a GitHub repository.", hint="Write it as owner/name.")
    if data is None:
        data = has_content()
    elif data and not has_content():
        raise InvalidArgumentError("SparkQuill's content is not installed.",
                                   hint="It comes with the full package: pip uninstall sparkquill-core, then pip install sparkquill")
    if target.exists() and (not target.is_dir() or any(p.name != ".git" for p in target.iterdir())):
        raise BuildError(f"{target} already exists and is not an empty folder.", hint="Choose a new folder.")

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".sparkquill-init-", dir=target.parent) as tmp:
            site = Path(tmp) / "site"
            site.mkdir()
            _fill(site, title, repository, data)
            target.mkdir(exist_ok=True)
            for item in sorted(site.iterdir()):
                shutil.move(item, target / item.name)
    except OSError as err:
        raise StorageError(f"Could not write {target}: {err.strerror or err}.") from err
    return NewSite(target, title, data, package_name())


__all__ = ["CONTENT", "CORE_PACKAGE", "FULL_PACKAGE", "NewSite", "WEB_CONTENT", "create_site", "has_content", "installed_twice",
           "package_name"]
