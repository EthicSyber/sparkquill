"""The Academy: lesson files, the extended Markdown, highlighting and the generated pages."""
from __future__ import annotations

import html as htmllib
import json
import re
import shutil

import pytest

from sparkquill.academy import (FRONT_MATTER_KEYS, build_academy_catalog, build_academy_search, link_resolver, load_academy,
                                parse_front_matter, render_site_pages)
from sparkquill.build import RUNNER_CSP, Project, build, check_project
from sparkquill.errors import ErrorCode, LessonValidationError
from sparkquill.highlight import highlight, language_label
from sparkquill.mdhtml import render_markdown

from .conftest import ROOT

ACADEMY = ROOT / "academy"
DECKS = [p.stem for p in (ROOT / "decks").glob("*.json")]
LABS = [p.stem for p in (ROOT / "labs").glob("*.json")]


def lesson(title="T", extra="", body="## Why\n\nBecause.\n"):
    return f"---\ntitle: {title}\n{extra}---\n{body}"


@pytest.fixture
def academy_dir(tmp_path):
    root = tmp_path / "academy"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "01-start.md").write_text(lesson("Start"), encoding="utf-8")
    track = root / "tracks" / "demo"
    track.mkdir(parents=True)
    (track / "_track.md").write_text("---\ntitle: Demo\nsummary: A demo.\nschool: Tests\norder: 2\n---\nIntro.\n",
                                     encoding="utf-8")
    (track / "01-one.md").write_text(lesson("One", "group: Part 1\ndecks: [csharp]\n"), encoding="utf-8")
    (track / "02-two.md").write_text(lesson("Two", "status: outline\n"), encoding="utf-8")
    shelf = root / "demo-reference"
    shelf.mkdir()
    (shelf / "_shelf.md").write_text("---\ntitle: Demo reference\nsummary: Look things up.\n---\nSee [one](/demo-reference/terms).\n",
                                     encoding="utf-8")
    (shelf / "01-terms.md").write_text(lesson("Terms", "group: Start here\n"), encoding="utf-8")
    return root


# ---------------------------------------------------------------- the real content

def test_the_real_academy_loads_cleanly():
    report = load_academy(ACADEMY, deck_ids=DECKS, lab_ids=LABS)
    assert report.problems == []
    academy = report.academy
    assert [t.id for t in academy.tracks] == ["csharp-guide", "pocket-quest", "sentinel", "aspnet", "cinderdeep", "csharp-tools", "csharp-full-scale", "javascript", "html-css", "javascript-full-scale", "web-templates",
                                                "python-projects", "python-full-scale", "django", "rust-tools", "rust-full-scale", "c-foundations", "c-full-scale", "cpp-foundations", "cpp-full-scale", "java-foundations", "java-full-scale", "sql-foundations", "sql-full-scale",
                                                "nosql-foundations", "nosql-full-scale", "kql-hunting", "kql-full-scale", "databases-full-scale", "linux-foundations", "linux-full-scale", "assembly", "compilers", "arithmetic", "algebra", "geometry", "algebra-2", "trigonometry", "precalculus", "calculus", "statistics", "linear-algebra", "discrete-math", "multivariable-calculus", "numerical-methods", "abstract-algebra", "real-analysis"]
    assert len(academy.docs) == 5 and len(academy.reference) >= 49
    assert [s.id for s in academy.shelves][:8] == ["reference", "web-reference", "python-reference", "rust-reference",
                                                 "c-reference", "sql-reference", "nosql-reference", "kql-reference"]
    assert academy.shelves[8].id == "networking-reference" and len(academy.shelves[8].pages) >= 21
    assert academy.shelves[9].id == "linux-reference" and len(academy.shelves[9].pages) >= 37
    assert academy.shelves[10].id == "cpp-reference" and len(academy.shelves[10].pages) == 24
    assert academy.shelves[0].title == "C# and .NET reference" and len(academy.shelf("web-reference").pages) >= 31
    assert len(academy.shelf("python-reference").pages) >= 32
    game = next(t for t in academy.tracks if t.id == "cinderdeep")
    assert game.school == "C# and .NET" and game.written == len(game.lessons) == 11
    tools = next(t for t in academy.tracks if t.id == "csharp-tools")
    assert tools.school == "C# and .NET" and tools.written == len(tools.lessons) == 6
    large = next(t for t in academy.tracks if t.id == "csharp-full-scale")
    assert large.school == "C# and .NET" and large.written == len(large.lessons) == 20
    pages = next(t for t in academy.tracks if t.id == "web-templates")
    assert pages.school == "Web: JavaScript, HTML and CSS" and pages.written == len(pages.lessons) >= 4
    python = next(t for t in academy.tracks if t.id == "python-projects")
    assert python.school == "Python" and python.written == 13 and len(python.lessons) == 13
    full = next(t for t in academy.tracks if t.id == "python-full-scale")
    assert full.school == "Python" and full.written == len(full.lessons) == 23
    js_full = next(t for t in academy.tracks if t.id == "javascript-full-scale")
    assert js_full.school.startswith("Web") and js_full.written == len(js_full.lessons) == 23
    django = next(t for t in academy.tracks if t.id == "django")
    assert django.school == "Python" and django.written == 23 and len(django.lessons) == 23
    assert len(academy.shelf("rust-reference").pages) >= 36
    rust = next(t for t in academy.tracks if t.id == "rust-tools")
    assert rust.school == "Rust" and rust.written == 12 and len(rust.lessons) == 12
    rust = next(t for t in academy.tracks if t.id == "rust-full-scale")
    assert rust.school == "Rust" and rust.written == len(rust.lessons) == 23
    assert len(academy.shelf("c-reference").pages) >= 27
    c = next(t for t in academy.tracks if t.id == "c-foundations")
    assert c.school == "C" and c.written == 12 and len(c.lessons) == 12
    big = next(t for t in academy.tracks if t.id == "c-full-scale")
    assert big.school == "C" and big.written == len(big.lessons) == 23
    cpp = next(t for t in academy.tracks if t.id == "cpp-foundations")
    assert cpp.school == "C++" and cpp.written == len(cpp.lessons) == 12
    cpp_full = next(t for t in academy.tracks if t.id == "cpp-full-scale")
    assert cpp_full.school == "C++" and cpp_full.written == len(cpp_full.lessons) == 22
    java = next(t for t in academy.tracks if t.id == "java-foundations")
    assert java.school == "Java" and java.written == len(java.lessons) == 19
    java_full = next(t for t in academy.tracks if t.id == "java-full-scale")
    assert java_full.school == "Java" and java_full.written == len(java_full.lessons) == 20
    assert len(academy.shelf("sql-reference").pages) >= 29
    sql = next(t for t in academy.tracks if t.id == "sql-foundations")
    assert sql.school == "SQL" and sql.written == 12 and len(sql.lessons) == 12 and sql.decks == ["sql"]
    sql_full = next(t for t in academy.tracks if t.id == "sql-full-scale")
    assert sql_full.school == "SQL" and sql_full.written == len(sql_full.lessons) == 21
    assert len(academy.shelf("nosql-reference").pages) >= 27
    nosql = next(t for t in academy.tracks if t.id == "nosql-foundations")
    assert nosql.school == "NoSQL" and nosql.written == 12 and len(nosql.lessons) == 12 and nosql.decks == ["nosql"]
    deep = next(t for t in academy.tracks if t.id == "nosql-full-scale")
    assert deep.school == "NoSQL" and deep.written == len(deep.lessons) == 23
    assert len(academy.shelf("kql-reference").pages) >= 27
    kql = next(t for t in academy.tracks if t.id == "kql-hunting")
    assert kql.school == "KQL" and kql.written == 13 and len(kql.lessons) == 13 and kql.decks == ["kql"]
    kql_full = next(t for t in academy.tracks if t.id == "kql-full-scale")
    assert kql_full.school == "KQL" and kql_full.written == len(kql_full.lessons) == 20
    databases = next(t for t in academy.tracks if t.id == "databases-full-scale")
    assert databases.school == "Databases" and databases.written == len(databases.lessons) == 24
    linux = next(t for t in academy.tracks if t.id == "linux-foundations")
    assert linux.school == "Linux" and linux.written == len(linux.lessons) == 13
    assert linux.decks == ["sysrecon-linux", "shells-use-cases"]
    linux_full = next(t for t in academy.tracks if t.id == "linux-full-scale")
    assert linux_full.school == "Linux" and linux_full.written == len(linux_full.lessons) == 22
    asm = next(t for t in academy.tracks if t.id == "assembly")
    compilers = next(t for t in academy.tracks if t.id == "compilers")
    assert compilers.school == asm.school and compilers.written == len(compilers.lessons) == 13
    assert asm.school == "Assembly and compilers" and asm.written == len(asm.lessons) == 12 and asm.decks == ["assembly"]
    trigonometry = next(t for t in academy.tracks if t.id == "trigonometry")
    assert trigonometry.school == "Mathematics" and trigonometry.written == len(trigonometry.lessons) >= 71 and trigonometry.decks == ["angles-and-the-unit-circle", "waves", "identities", "trigonometric-equations", "triangles-without-a-right-angle", "vectors-and-polar-form"]
    precalculus = next(t for t in academy.tracks if t.id == "precalculus")
    assert precalculus.school == "Mathematics" and precalculus.written == len(precalculus.lessons) >= 54 and precalculus.decks == ["conic-sections", "curves-and-space", "systems-and-matrices", "limits-and-rates-of-change"]
    statistics = next(t for t in academy.tracks if t.id == "statistics")
    assert statistics.school == "Mathematics" and statistics.written == len(statistics.lessons) >= 96 and statistics.decks == ["describing-data", "chance", "distributions", "samples-and-estimates", "tests", "connections"]
    linear = next(t for t in academy.tracks if t.id == "linear-algebra")
    assert linear.school == "Mathematics" and linear.written == len(linear.lessons) >= 80 and linear.decks == ["vectors-and-combinations", "matrices-as-machines", "spaces-and-bases", "lengths-and-right-angles", "eigenvalues"]
    arithmetic = next(t for t in academy.tracks if t.id == "arithmetic")
    assert arithmetic.school == "Mathematics" and arithmetic.written == len(arithmetic.lessons) >= 80 and arithmetic.decks == ["four-operations", "fractions", "decimals", "negative-numbers", "ratios-and-percentages"]
    several = next(t for t in academy.tracks if t.id == "multivariable-calculus")
    assert several.school == "Mathematics" and several.written == len(several.lessons) >= 80 and several.decks == ["surfaces-and-slopes", "peaks-and-valleys", "double-and-triple-integrals", "curves-and-vector-fields", "flux-and-the-big-theorems"]
    abstract = next(t for t in academy.tracks if t.id == "abstract-algebra")
    assert abstract.school == "Mathematics" and abstract.written == len(abstract.lessons) >= 80 and abstract.decks == ["symmetry-and-groups", "inside-a-group", "groups-at-work", "rings-and-polynomials", "fields-and-codes"]
    real = next(t for t in academy.tracks if t.id == "real-analysis")
    assert real.school == "Mathematics" and real.written == len(real.lessons) == 80 and real.decks == ["limits-of-sequences", "infinite-sums", "continuity", "slopes-and-areas-with-proof", "sequences-of-functions"]
    numerical = next(t for t in academy.tracks if t.id == "numerical-methods")
    assert numerical.school == "Mathematics" and numerical.written == len(numerical.lessons) >= 80 and numerical.decks == ["rounding-and-errors", "solving-step-by-step", "curves-through-points", "slopes-and-areas-from-numbers", "simulating-motion"]
    discrete = next(t for t in academy.tracks if t.id == "discrete-math")
    assert discrete.school == "Mathematics" and discrete.written == len(discrete.lessons) >= 96 and discrete.decks == ["logic-and-proofs", "sets-functions-relations", "counting", "graphs-and-networks", "whole-numbers-and-primes", "math-behind-encryption"]
    calculus = next(t for t in academy.tracks if t.id == "calculus")
    assert calculus.school == "Mathematics" and calculus.written == len(calculus.lessons) >= 92 and calculus.decks == ["derivatives", "derivatives-at-work", "integrals", "integrals-at-work", "series", "differential-equations"]
    algebra_2 = next(t for t in academy.tracks if t.id == "algebra-2")
    assert algebra_2.school == "Mathematics" and algebra_2.written == len(algebra_2.lessons) >= 63 and algebra_2.decks == ["functions", "complex-numbers", "zeros-fractions-roots", "exponentials-and-logarithms", "sequences-and-series"]
    geometry = next(t for t in academy.tracks if t.id == "geometry")
    assert geometry.school == "Mathematics" and geometry.written == len(geometry.lessons) >= 75 and geometry.decks == ["lines-and-angles", "congruent-triangles", "quadrilaterals-and-polygons", "similar-shapes", "right-triangles", "circles", "area-and-volume", "coordinates-and-moves"]
    algebra = next(t for t in academy.tracks if t.id == "algebra")
    assert algebra.school == "Mathematics" and algebra.written == len(algebra.lessons) >= 69 and algebra.decks == ["solving-equations", "lines-and-systems", "inequalities", "powers-and-roots", "polynomials", "factoring", "quadratic-equations"]
    assert sum(len(t.lessons) for t in academy.tracks) >= 150
    assert sum(t.written for t in academy.tracks) >= 35
    keys = [p.key for p in academy.pages()]
    assert len(keys) == len(set(keys))
    assert all(len(k) <= 64 for k in keys)  # profiles keep keys up to 64 characters


def test_every_real_page_renders_without_problems():
    report = load_academy(ACADEMY, deck_ids=DECKS, lab_ids=LABS)
    template = (ROOT / "web" / "academy.html").read_text(encoding="utf-8")
    pages, problems = render_site_pages(report.academy, template, deck_titles={d: d for d in DECKS},
                                        lab_titles={lab: lab for lab in LABS})
    assert problems == []
    assert "academy/sentinel/s02-parsing-log-lines.html" in pages and "academy/sentinel/index.html" in pages
    for path, text in pages.items():
        assert "<script>" not in text, path  # never inline code
        assert text.count("<script ") == 2, path  # guard.js and the page module


def test_lessons_link_to_real_decks_and_labs():
    academy = load_academy(ACADEMY).academy
    linked = [p for p in academy.pages() if p.decks or p.labs]
    assert len(linked) >= 40
    assert all(t.decks for t in academy.tracks)


def test_highlighting_keeps_every_character():
    blocks = 0
    for f in ACADEMY.rglob("*.md"):
        for m in re.finditer(r"^```(\w*)[^\n]*\n(.*?)^```", f.read_text(encoding="utf-8"), re.S | re.M):
            code = m.group(2)[:-1]
            out = highlight(code, m.group(1))
            assert htmllib.unescape(re.sub(r"</?span[^>]*>", "", out)) == code, f
            assert re.sub(r'<span class="tok-[a-z]+">|</span>', "", out).count("<") == 0, f
            blocks += 1
    assert blocks > 300


def test_highlight_spans_and_labels():
    out = highlight('var s = "hi"; // note\nint n = 42;', "csharp")
    assert '<span class="tok-keyword">var</span>' in out and '<span class="tok-string">"hi"</span>' in out
    assert '<span class="tok-comment">// note</span>' in out and '<span class="tok-number">42</span>' in out
    assert '<span class="tok-keyword">&lt;p</span>' in highlight('<p class="x">a</p>', "html")
    assert highlight("<b>", "nope") == "&lt;b&gt;"
    assert language_label("csharp") == "C#" and language_label("js") == "JavaScript"
    c = highlight('#include <stdio.h>\nint main(void) { return 0; } // done', "c")
    assert '<span class="tok-keyword">#include</span> &lt;stdio.h&gt;' in c and '<span class="tok-type">int</span>' in c
    assert '<span class="tok-comment">// done</span>' in c and language_label("c") == "C"
    cpp = highlight('#include <map>\nconst auto n = 1\'000\'000; std::string s = R"(a "b" \\)"; // é\nchar c = \'x\';', "cpp")
    assert '<span class="tok-keyword">#include</span> &lt;<span class="tok-type">map</span>&gt;' in cpp and '<span class="tok-type">string</span> s' in cpp
    assert '<span class="tok-string">R"(a "b" \\)"</span>; <span class="tok-comment">// é</span>' in cpp
    assert '<span class="tok-number">1\'000\'000</span>;' in cpp and '<span class="tok-string">\'x\'</span>;' in cpp
    assert language_label("cpp") == "C++"
    assert '<span class="tok-keyword">fn</span> f(n: <span class="tok-type">int</span>)' in highlight("fn f(n: int) { }", "flint")
    asm = highlight('Lnext:\n    ldrb w2, [x1], #1  // it\'s one byte\n    cmp eax, 0x2a\n    .asciz "hi"', "asm")
    assert '<span class="tok-name">Lnext</span>:' in asm and '    <span class="tok-keyword">ldrb</span> <span class="tok-type">w2</span>' in asm
    assert '<span class="tok-number">#1</span>  <span class="tok-comment">// it\'s one byte</span>' in asm
    assert '<span class="tok-type">eax</span>, <span class="tok-number">0x2a</span>' in asm and language_label("asm") == "Assembly"
    assert '<span class="tok-keyword">.asciz</span> <span class="tok-string">"hi"</span>' in asm
    java = highlight('final var s = """\n  "hi" // no comment\n  """; int n = 1_999; // yes', "java")
    assert java.count("tok-comment") == 1 and java.count("tok-string") == 1 and '<span class="tok-type">int</span>' in java
    rs = highlight("fn first<'a>(s: &'a str) -> char { 'x' }", "rust")
    assert '<span class="tok-keyword">fn</span>' in rs and '<span class="tok-string">\'x\'</span>' in rs
    assert language_label("toml") == "TOML" and language_label("cmake") == "CMake"
    assert language_label("razor") == "Razor" and language_label("ini") == "INI"
    sql = highlight("select name from t where x = 'a' -- note\nAND n > 42 AND d::date IS NOT NULL", "sql")
    assert '<span class="tok-keyword">select</span>' in sql and '<span class="tok-keyword">AND</span>' in sql
    assert '<span class="tok-string">\'a\'</span>' in sql and '<span class="tok-comment">-- note</span>' in sql
    assert '<span class="tok-type">date</span>' in sql and '<span class="tok-number">42</span>' in sql
    kql = highlight('SigninLogs\n| where ResultType != "0" // failed\n| summarize count() by bin(TimeGenerated, 1h)', "kql")
    assert '<span class="tok-keyword">summarize</span>' in kql and '<span class="tok-comment">// failed</span>' in kql
    assert '<span class="tok-string">"0"</span>' in kql and "SigninLogs" in kql and "<span class=\"tok-name\">" not in kql
    assert language_label("sql") == "SQL" and language_label("kql") == "KQL" and language_label("kusto") == "KQL"


# ---------------------------------------------------------------- front matter and folder rules

def test_front_matter_parsing():
    meta, body = parse_front_matter('---\ntitle: "A: B"\nsummary: [Authorize], roles.\ndecks: [a, b]\n---\nBody\n')
    assert meta == {"title": "A: B", "summary": "[Authorize], roles.", "decks": ["a", "b"]} and body == "Body\n"
    for bad in ("no front matter", "---\ntitle: x\n", "---\ntitle: x\ntitle: y\n---\n", "---\nnot a pair\n---\n",
                '---\ntitle: "open\n---\n'):
        with pytest.raises(LessonValidationError) as err:
            parse_front_matter(bad)
        assert err.value.code == ErrorCode.LESSON_INVALID and err.value.issues


def test_a_good_folder_loads(academy_dir):
    report = load_academy(academy_dir, deck_ids=["csharp"], lab_ids=[])
    assert report.problems == []
    track = report.academy.tracks[0]
    assert (track.id, track.order, track.written, len(track.lessons)) == ("demo", 2, 1, 2)
    assert [p.key for p in report.academy.pages()] == ["docs/start", "demo/one", "demo/two", "demo-reference/terms"]
    shelf = report.academy.shelf("demo-reference")
    assert (shelf.title, shelf.summary, [p.path for p in shelf.pages]) == (
        "Demo reference", "Look things up.", ["academy/demo-reference/terms.html"])
    assert report.academy.section("demo-reference") == shelf.pages and report.academy.reference == []
    assert track.lessons[0].path == "academy/demo/one.html" and track.lessons[1].outline


@pytest.mark.parametrize("change, expected", [
    (lambda r: (r / "stray.txt").write_text("x"), "stray.txt does not belong"),
    (lambda r: (r / "docs" / "notes.md").write_text(lesson()), "docs/notes.md is not a lesson file"),
    (lambda r: (r / "docs" / "02-start.md").write_text(lesson()), "reuses a slug"),
    (lambda r: (r / "tracks" / "empty").mkdir(), "has no _track.md"),
    (lambda r: (r / "tracks" / "docs").mkdir(), "is not a track folder"),
    (lambda r: (r / "tracks" / "demo" / "03-x.md").write_text(lesson(extra="colour: red\n")), "colour: is not allowed"),
    (lambda r: (r / "tracks" / "demo" / "03-x.md").write_text(lesson(extra="status: draft\n")), "status: must be one of"),
    (lambda r: (r / "tracks" / "demo" / "03-x.md").write_text(lesson(extra="labs: [no-such-lab]\n")), "no lab with id"),
    (lambda r: (r / "tracks" / "demo" / "03-x.md").write_text("---\nsummary: s\n---\n"), "title: is required"),
    (lambda r: (r / "tracks" / "demo" / "_track.md").write_text("---\ntitle: x\n---\n"), "school: is required"),
    (lambda r: (r / "tracks" / "web-reference").mkdir(), "is not a track folder"),
    (lambda r: (r / "rust-reference").mkdir(), "rust-reference has no _shelf.md"),
    (lambda r: (r / "demo-reference" / "_shelf.md").write_text("---\ntitle: x\n---\n"), "summary: is required"),
    (lambda r: (r / "demo-reference" / "_shelf.md").write_text("---\ntitle: x\nsummary: y\nschool: z\n---\n"),
     "school: is not allowed"),
    (lambda r: (r / "demo-reference" / "notes.txt").write_text("x"), "demo-reference/notes.txt is not a lesson file"),
])
def test_folder_rules_are_strict(academy_dir, change, expected):
    change(academy_dir)
    problems = load_academy(academy_dir, deck_ids=["csharp"], lab_ids=[]).problems
    assert any(expected in p for p in problems), problems


def test_allowed_keys_are_documented():
    doc = (ACADEMY / "docs" / "04-adding-content.md").read_text(encoding="utf-8")
    for keys in FRONT_MATTER_KEYS.values():
        for key in keys:
            assert f"`{key}`" in doc, key


# ---------------------------------------------------------------- extended Markdown

def test_a_list_can_follow_a_paragraph_line_in_lessons():
    md = "> [!PROJECT]\n> Build it:\n> 1. read\n> 2. print\n\nWe saw 3. items\n2. not a list start\n"
    doc = render_markdown(md, extended=True, skip_title=False)
    assert "<p>Build it:</p><ol><li>read</li><li>print</li></ol>" in doc.html.replace("\n", "")
    assert "<p>We saw 3. items 2. not a list start</p>" in doc.html
    plain = render_markdown("Docs keep:\n- the old rule\n")
    assert "<p>Docs keep: - the old rule</p>" in plain.html


def test_callouts_reveals_lists_and_code():
    md = """> [!TIP]
> Use **this**.

:::solution Project solution
```csharp
var x = 1;
```
:::

- one
  - nested
- [x] done

```js run
console.log(1)
```
"""
    doc = render_markdown(md, extended=True, skip_title=False)
    assert doc.problems == []
    assert '<div class="callout callout--tip" role="note"><p class="callout__title">Tip</p><p>Use <strong>this</strong>.</p></div>' in doc.html
    assert '<details class="reveal reveal--solution"><summary>Project solution</summary>' in doc.html
    assert '<span class="code__lang">C#</span>' in doc.html and 'data-copy' in doc.html
    assert "<ul><li>one<ul><li>nested</li></ul></li><li>" in doc.html and "task--done" in doc.html
    assert 'data-run="js"' in doc.html and "data-run-btn hidden" in doc.html
    assert "console.log(1)" in doc.plain


def test_extended_markdown_reports_mistakes():
    doc = render_markdown("> [!SHOUT]\n> x\n\n:::spoiler\nx\n:::\n\n```python run\nx\n```\n\n:::hint\nnever closed\n",
                          extended=True, skip_title=False)
    joined = " | ".join(doc.problems)
    assert "[!SHOUT] is not a callout kind" in joined and ":::spoiler is not a reveal kind" in joined
    assert "only js and html blocks can run" in joined and ":::hint block is never closed" in joined


def test_lesson_html_is_escaped():
    doc = render_markdown('<script>alert(1)</script> [x](javascript:alert(1))\n\n```html run\n<img src=x onerror=alert(1)>\n```\n',
                          extended=True, skip_title=False)
    assert "<script" not in doc.html and "<img" not in doc.html and "javascript:" not in doc.html
    assert any(p.startswith("link to javascript:") and p.endswith("is not allowed") for p in doc.problems)


def test_root_links_resolve_or_are_reported():
    academy = load_academy(ACADEMY).academy
    resolve = link_resolver(academy, ["csharp"], ["bash-basics"])
    assert resolve("/tracks/html-css/h13-grid") == "../html-css/h13-grid.html"
    assert resolve("/tracks/sentinel") == "../sentinel/index.html"
    assert resolve("/docs/lab-setup#2-git") == "../docs/lab-setup.html#2-git"
    assert resolve("/reference") == "../reference/index.html"
    assert resolve("/decks/generate:equations") == "../../play.html?deck=generate:equations" and resolve("/decks/generate:nothing") is None
    assert resolve("/math") == "../../math.html" and resolve("/math#2x%2B3 = (11)") == "../../math.html#2x%2B3%20%3D%20%2811%29"
    assert resolve("/reference/linq") == "../reference/linq.html"
    assert resolve("/reference/glossary") == "../reference/glossary.html"
    assert resolve("/web-reference/css-grid") == "../web-reference/css-grid.html"
    assert resolve("/web-reference") == "../web-reference/index.html"
    assert resolve("/python-reference/asyncio") == "../python-reference/asyncio.html"
    assert resolve("/tracks/python-projects/p03-log-analyzer") == "../python-projects/p03-log-analyzer.html"
    assert resolve("/academy#notes") == "../../academy.html#notes"
    assert resolve("/decks/csharp") == "../../play.html?deck=csharp"
    assert resolve("/labs/bash-basics") == "../../terminal.html?lab=bash-basics"
    for bad in ("/tracks/nope", "/tracks/sentinel/nope", "/notes", "/decks/nope", "/docs/a/b", "/web-reference/x", "/python-reference/x",
                "/rust-reference/x",
                "/reference/nope"):
        assert resolve(bad) is None, bad
    doc = render_markdown("[gone](/tracks/nope/x)", extended=True, skip_title=False, resolve_link=resolve)
    assert doc.problems == ["link to /tracks/nope/x does not match any page"] and "<a" not in doc.html


def test_docs_mode_is_unchanged_by_extended_features():
    doc = render_markdown("> [!TIP]\n> x\n\n:::hint\ny\n:::\n")
    assert "callout" not in doc.html and "<details" not in doc.html and doc.problems == []


# ---------------------------------------------------------------- the build

@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return build(Project(ROOT), tmp_path_factory.mktemp("academy") / "_site")


def test_build_writes_the_academy(site):
    out = site.out
    assert site.lessons >= 180
    lesson_page = (out / "academy" / "sentinel" / "s02-parsing-log-lines.html").read_text(encoding="utf-8")
    assert '<h1 class="page-title">S2: Parsing log lines safely</h1>' in lesson_page
    assert 'data-key="sentinel/s02-parsing-log-lines"' in lesson_page and "Practice in SparkQuill" in lesson_page
    assert 'href="../../terminal.html?lab=linux-pipes-and-text"' in lesson_page
    assert 'src="../../assets/js/pages/lesson.js?v=' in lesson_page
    home = (out / "academy.html").read_text(encoding="utf-8")
    assert 'href="academy/sentinel/index.html" data-section="sentinel"' in home and "is filled in when" not in home
    index = json.loads((out / "academy" / "index.json").read_text(encoding="utf-8"))
    assert index["schema"] == "sparkquill.academy/1" and index["schools"] == ["C# and .NET", "Web: JavaScript, HTML and CSS", "Python", "Rust", "C", "C++", "Java", "SQL", "NoSQL", "KQL", "Databases", "Linux", "Assembly and compilers", "Mathematics"]
    assert index == build_academy_catalog(load_academy(ACADEMY).academy)
    search = json.loads((out / "academy" / "search.json").read_text(encoding="utf-8"))
    assert search == build_academy_search(load_academy(ACADEMY).academy)
    assert 'id="search-status"' in home
    assert "reference" not in index and index["shelves"][0]["id"] == "reference"
    assert index["shelves"][0]["pages"][0]["key"] == "reference/glossary"
    shelf_index = (out / "academy" / "reference" / "index.html").read_text(encoding="utf-8")
    assert "C# and .NET reference" in shelf_index and 'href="glossary.html"' in shelf_index
    assert '<h3 class="lesson-list__group">How to</h3>' in shelf_index
    assert 'href="academy/reference/index.html" data-section="reference"' in home
    info = json.loads((out / "build-info.json").read_text(encoding="utf-8"))
    assert info["lessons"] == site.lessons and "academy/javascript/j03-conversion-and-coercion.html" in info["files"]


@pytest.fixture
def academy_project(project):
    shutil.copytree(ACADEMY, project / "academy")
    shutil.copytree(ROOT / "decks", project / "decks", dirs_exist_ok=True)
    shutil.copytree(ROOT / "labs", project / "labs")
    return project


def test_check_reports_a_broken_lesson_link(academy_project):
    f = academy_project / "academy" / "tracks" / "sentinel" / "02-s02-parsing-log-lines.md"
    f.write_text(f.read_text(encoding="utf-8") + "\nSee [this](/tracks/sentinel/s99-nope).\n", encoding="utf-8")
    problems, _ = check_project(Project(academy_project))
    assert problems == ["academy/tracks/sentinel/02-s02-parsing-log-lines.md: link to /tracks/sentinel/s99-nope "
                        "does not match any page"]


def test_runner_is_the_only_page_allowed_inline_code(academy_project):
    web = academy_project / "web"
    runner = (web / "runner.html").read_text(encoding="utf-8")
    assert f'content="{RUNNER_CSP}"' in runner
    (web / "runner.html").write_text(runner.replace("connect-src 'none'", "connect-src *"), encoding="utf-8")
    other = (web / "about.html").read_text(encoding="utf-8")
    (web / "about.html").write_text(other.replace("script-src 'self'", "script-src 'self' 'unsafe-inline'"), encoding="utf-8")
    problems, _ = check_project(Project(academy_project))
    assert "web/runner.html: the runner page must use exactly RUNNER_CSP (see sparkquill.build)" in problems
    assert "web/about.html: CSP must not allow unsafe-inline or unsafe-eval" in problems


def test_academy_page_needs_its_slot(academy_project):
    page = academy_project / "web" / "academy.html"
    page.write_text(page.read_text(encoding="utf-8").replace("<!-- sparkquill:academy-tracks -->", ""), encoding="utf-8")
    problems, _ = check_project(Project(academy_project))
    assert any("web/academy.html: needs one <!-- sparkquill:academy-tracks -->" in p for p in problems)


def test_cli_lists_tracks(capsys):
    from sparkquill.cli import run
    assert run(["academy", "--root", str(ROOT), "--json"]) == 0
    tracks = json.loads(capsys.readouterr().out)
    assert tracks[2]["id"] == "sentinel" and tracks[2]["school"] == "C# and .NET"
    assert run(["academy", "sentinel", "--root", str(ROOT), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["lessons"][0]["key"] == "sentinel/s00-the-business-case"
    assert run(["academy", "reference", "--root", str(ROOT), "--json"]) == 0
    shelf = json.loads(capsys.readouterr().out)
    assert shelf["id"] == "reference" and shelf["pages"][0]["key"] == "reference/glossary"
    assert run(["academy", "--root", str(ROOT)]) == 0
    assert "C# and .NET reference:" in capsys.readouterr().out
    assert run(["academy", "nope", "--root", str(ROOT)]) == 1
    assert "SQ_LESSON_INVALID" in capsys.readouterr().err


def test_lessons_assume_no_other_language():
    """Lessons and reference pages stand on their own: no comparison boxes or "coming from X" framing."""
    banned = re.compile(r"\[!(PYTHON|RUST)\]|coming from (c#|python|rust|javascript|c\b|a programming)|"
                        r"if you know (c#|python|rust)|twin of [cm]\d", re.IGNORECASE)
    hits = []
    for path in sorted(ACADEMY.rglob("*.md")):
        rel = path.relative_to(ACADEMY).as_posix()
        if rel.endswith("04-adding-content.md") or rel.endswith("-coming-from-csharp-and-python.md") \
                or rel.endswith("04-coming-from-other-languages.md"):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if banned.search(line):
                hits.append(f"{rel}:{number}: {line.strip()[:80]}")
    assert hits == []


def test_html_highlight_keeps_razor_attribute_text():
    out = highlight('<link rel="stylesheet" href="@Assets["app.css"]" />', "razor")
    assert htmllib.unescape(re.sub(r"</?span[^>]*>", "", out)) == '<link rel="stylesheet" href="@Assets["app.css"]" />'
