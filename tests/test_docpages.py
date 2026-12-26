"""The guides and references of the website: docs/*.md as pages."""
import re

import pytest

from sparkquill.build import Project, check_docs, render_api_page
from sparkquill.docpages import PAGES, SOURCES, page_path, png_size, render_doc_pages, site_link
from sparkquill.mdhtml import render_markdown
from tests.conftest import ROOT

DOCS = ROOT / "docs"
TEMPLATE = (ROOT / "web" / "docs.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def pages():
    problems, found, _ = check_docs(Project(ROOT))
    assert problems == []
    return found


def test_every_doc_is_listed_everywhere(pages):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert list(pages) == [page_path(name) for name in PAGES]
    for name in (*PAGES, "PYTHON"):
        assert f'href="{page_path(name)}"' in TEMPLATE
        assert f"/{page_path(name)})" in readme and f"docs/{name}.md)" in readme
    for source in SOURCES:
        assert f'"docs/{source}" = "sparkquill/data/docs/{source}"' in pyproject


def test_links_between_pages_reach_a_heading(pages):
    api = render_api_page((ROOT / "web/api.html").read_text(encoding="utf-8"), (DOCS / "PYTHON.md").read_text(encoding="utf-8"),
                          site_link(DOCS, ""))
    ids = {path: set(re.findall(r'id="([^"]+)"', text)) for path, text in {**pages, "api.html": api}.items()}
    checked = 0
    for path, text in {**pages, "api.html": api}.items():
        for target, anchor in re.findall(r'href="([^"#]*)#([^"]+)"', text):
            place = path if not target else target.removeprefix("../") if path != "api.html" else target
            if place in ids:
                assert anchor in ids[place], f"{path}: {target}#{anchor}"
                checked += 1
    assert checked > 40


def test_the_share_dialog_links_to_a_heading(pages):
    script = (ROOT / "web/assets/js/ui/share.js").read_text(encoding="utf-8")
    path, anchor = re.search(r"href: '(docs/[^'#]+)#([^']+)'", script).groups()
    assert f'id="{anchor}"' in pages[path]


def test_links_stay_inside_the_site(tmp_path):
    (tmp_path / "CLI.md").touch()
    link = site_link(tmp_path, "../")
    assert link("CLI.md#csv-columns") == "../docs/cli.html#csv-columns"
    assert link("https://ethicsyber.github.io/sparkquill/builder.html") == "../builder.html"
    assert link("https://ethicsyber.github.io/sparkquill/") == "../" and site_link(tmp_path, "")("https://ethicsyber.github.io/sparkquill/") == "./"
    assert link("SCHEMA.md") is link("#here") is link("https://example.com/") is None  # not in this folder, or not ours


def test_pictures(tmp_path):
    png = (DOCS / "pictures" / "share.png").read_bytes()
    assert png_size(png)[0] > 100 and png_size(b"GIF89a") is None
    (tmp_path / "pictures").mkdir()
    for name in ("a.png", "unused.png"):
        (tmp_path / "pictures" / name).write_bytes(png)
    (tmp_path / "CLI.md").write_text('# T\n\n![A "box" <b>](pictures/a.png)\n\n![Gone](pictures/gone.png)\n\n![Out](pictures/../CLI.md)\n', encoding="utf-8")
    problems, pages, pictures = render_doc_pages(tmp_path, TEMPLATE)
    assert re.search(r'<img src="pictures/a\.png" alt="A &quot;box&quot; &lt;b&gt;" width="\d+" height="\d+" loading="lazy">', pages["docs/cli.html"])
    assert list(pictures) == ["docs/pictures/a.png"]
    assert problems == ["docs/CLI.md: picture pictures/gone.png is missing or not a PNG",
                        "docs/CLI.md: picture pictures/../CLI.md is missing or not a PNG",
                        "docs/pictures/unused.png: no page shows it"]
    assert "<img" not in render_markdown("![A](pictures/a.png)").html  # off unless asked for


def test_a_site_without_docs_pages_still_builds(project):
    (project / "web" / "docs.html").unlink()
    assert check_docs(Project(project)) == ([], {}, {})
    assert render_doc_pages(project / "nowhere", TEMPLATE) == ([], {}, {})
