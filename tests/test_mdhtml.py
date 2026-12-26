"""The Markdown renderer behind the website's Python API page, and the page itself."""
import re

import pytest

from sparkquill.build import Project, build, check_project, render_api_page
from sparkquill.errors import InvalidArgumentError
from sparkquill.mdhtml import DOCS_BASE, render_markdown, slugify
from tests.conftest import ROOT


def test_heading_ids_follow_github():
    assert slugify("`validate`: check deck and lab files") == "validate-check-deck-and-lab-files"
    assert slugify("`Deck`, `Question`, `Choice`") == "deck-question-choice"
    assert slugify("Typed answers (`sparkquill.matching`)") == "typed-answers-sparkquillmatching"
    doc = render_markdown("# Title\n\n## Errors\n\n### Errors\n\n## Errors\n")
    assert doc.title == "Title"
    assert [h.id for h in doc.headings] == ["errors", "errors-1", "errors-2"]
    assert '<h3 id="errors-1">Errors</h3>' in doc.html


def test_everything_is_escaped():
    doc = render_markdown('Hi <script>alert(1)</script> & "q"\n\n```html\n<img src=x onerror=alert(1)>\n```\n')
    assert "<script" not in doc.html and "<img" not in doc.html
    assert "&lt;script&gt;" in doc.html and "&lt;img src=x onerror=alert(1)&gt;" in doc.html
    assert '<pre><code class="lang-html">' in doc.html


def test_links_are_made_safe():
    doc = render_markdown("[a](javascript:alert`1`) [b](https://x.example/?a=1&b=2) [c](SCHEMA.md#labs) "
                          "[d](#errors) [e](../secret) [f](data:text/html,x) [g](mailto:me@example.com)")
    assert "javascript:" not in doc.html and "data:" not in doc.html and "../secret" not in doc.html
    assert 'href="https://x.example/?a=1&amp;b=2" rel="noopener"' in doc.html
    assert f'href="{DOCS_BASE}SCHEMA.md#labs"' in doc.html
    assert 'href="#errors">d</a>' in doc.html and 'href="mailto:me@example.com">g</a>' in doc.html
    assert doc.html.startswith("<p>a <a") and " e f " in doc.html  # the text stays, the link goes


def test_tables_lists_quotes_and_inline_marks():
    doc = render_markdown("| A | B |\n|---|:---:|\n| `x \\| y` | **bold** and *it* |\n\n"
                          "- one\n- two\n  continued\n\n1. first\n2. second\n\n> note\n\n---\n")
    assert "<th>A</th><th>B</th>" in doc.html
    assert "<td><code>x | y</code></td><td><strong>bold</strong> and <em>it</em></td>" in doc.html
    assert "<ul><li>one</li><li>two continued</li></ul>" in doc.html
    assert "<ol><li>first</li><li>second</li></ol>" in doc.html
    assert "<blockquote><p>note</p></blockquote>" in doc.html and "<hr>" in doc.html


def test_refuses_non_text():
    with pytest.raises(InvalidArgumentError):
        render_markdown(b"# bytes")


def test_python_reference_anchors_all_resolve():
    doc = render_markdown((ROOT / "docs" / "PYTHON.md").read_text(encoding="utf-8"))
    ids = {h.id for h in doc.headings}
    assert {"install", "command-line", "library-api", "errors", "recipes"} <= ids
    assert set(re.findall(r'href="#([^"]+)"', doc.html)) <= ids
    for href in re.findall(r'href="([^"#][^"]*)"', doc.html):
        assert href.startswith(("https://", "mailto:")), href


def test_api_page_is_built_from_python_md(tmp_path):
    report = build(Project(ROOT), tmp_path / "_site")
    page = (report.out / "api.html").read_text(encoding="utf-8")
    assert '<h2 id="library-api">Library API</h2>' in page
    assert '<a href="#terminal-lab-sparkquilllabs">Terminal Lab (sparkquill.labs)</a>' in page
    assert "is filled in from" not in page  # the placeholder was replaced
    assert page.count("<script") == 2  # the guard and the page module
    slots = "<!-- sparkquill:api-toc --><!-- /sparkquill:api-toc --><!-- sparkquill:api-body --><!-- /sparkquill:api-body -->"
    filled = render_api_page(slots, "# T\n\n## A\n\n### B\n\n## C\n")
    assert '<ul><li><a href="#a">A</a><ul><li><a href="#b">B</a></li></ul></li><li><a href="#c">C</a></li></ul>' in filled


def test_api_page_needs_its_slots(project):
    api = project / "web" / "api.html"
    api.write_text(api.read_text(encoding="utf-8").replace("<!-- sparkquill:api-body -->", ""), encoding="utf-8")
    problems, _ = check_project(Project(project))
    assert any("web/api.html: needs one <!-- sparkquill:api-body -->" in p for p in problems)


def test_api_code_wraps_instead_of_hiding():
    css = (ROOT / "web" / "assets" / "css" / "sparkquill.css").read_text(encoding="utf-8")
    rule = re.search(r"\.api-doc pre \{[^}]*white-space: pre-wrap;[^}]*\}", css)
    assert rule and "overflow-wrap: anywhere" in rule.group(0)


def test_a_list_that_goes_on_after_some_text_keeps_its_numbers():
    text = "1. one\n2. two\n\nAnd then:\n\n3. three\n4. four\n"
    for extended in (False, True):
        html = render_markdown(text, extended=extended).html
        assert "<ol><li>one" in html and '<ol start="3"><li>three' in html


def test_a_graph_with_a_mistake_is_reported_with_its_line():
    page = render_markdown("```graph\nalt: A line.\ny = x\nA = (1, 2)\n```\n")
    assert page.problems == ['graph: line 3: "A" does not start any line of a graph.']
    assert "<pre><code>alt: A line." in page.html
