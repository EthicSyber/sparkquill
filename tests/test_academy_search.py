"""The Academy's full-text index: sections, plain text, the size guard and the built file."""
from __future__ import annotations


import pytest

from sparkquill import academy as academy_mod
from sparkquill.academy import ACADEMY_SEARCH_SCHEMA, build_academy_catalog, build_academy_search, load_academy
from sparkquill.errors import ErrorCode, SearchIndexError
from sparkquill.mdhtml import render_markdown, search_text

from .conftest import ROOT

DOC = """Intro with **bold** and a [link](https://example.com).

## First part

Prose with `TryParse` and *emphasis*.

```csharp
var ok = int.TryParse(text, out int n);
Console.WriteLine(ok);
```

### A sub-heading

More prose.

## First part

The same title again gets its own anchor.
"""


def test_sections_split_on_level_two_headings():
    sections = render_markdown(DOC, extended=True, skip_title=False).sections
    assert [(s.anchor, s.title) for s in sections] == [("", ""), ("first-part", "First part"), ("first-part-1", "First part")]
    assert sections[0].text == "Intro with bold and a link."
    first = sections[1]
    assert first.text == "Prose with TryParse and emphasis. A sub-heading More prose."
    assert "var ok" not in first.text, "code blocks are indexed by name, not as prose"
    assert first.code.split() == ["var", "int.TryParse", "text", "out", "int", "Console.WriteLine"]


def test_search_text_keeps_inline_code():
    assert search_text("deref `*p` or `a * b`, **not** *this*") == "deref *p or a * b, not this"
    assert search_text("2 * 3 =\n  6") == "2 * 3 = 6"


def test_real_index_covers_every_page_once():
    academy = load_academy(ROOT / "academy").academy
    index = build_academy_search(academy)
    assert index["schema"] == ACADEMY_SEARCH_SCHEMA
    keys = [key for key, _ in index["pages"]]
    assert len(keys) == len(set(keys)) == sum(1 for _ in academy.pages())
    catalog = build_academy_catalog(academy)
    assert set(keys) == {e["key"] for e in catalog["docs"]} | {e["key"] for t in catalog["tracks"] for e in t["lessons"]} \
        | {e["key"] for s in catalog["shelves"] for e in s["pages"]}
    s2 = dict(index["pages"])["sentinel/s02-parsing-log-lines"]
    assert any("NotNullWhen" in f"{text} {code}" for _, _, text, code in s2)
    assert all(len(section) == 4 and all(isinstance(v, str) for v in section) for _, sections in index["pages"] for section in sections)


def test_a_code_name_is_listed_once_per_page():
    index = build_academy_search(load_academy(ROOT / "academy").academy)
    for key, sections in index["pages"]:
        names = [name for _, _, _, code in sections for name in code.split()]
        assert len(names) == len(set(names)), key


def test_every_name_in_code_is_still_found_on_its_page():
    academy = load_academy(ROOT / "academy").academy
    for page, (key, sections) in zip(academy.pages(), build_academy_search(academy)["pages"], strict=True):
        assert page.key == key
        prose = "\n".join(f"{heading}\n{text}" for _, heading, text, _ in sections).lower()
        listed = {name.lower() for *_, code in sections for name in code.split()}
        for section in render_markdown(page.body, extended=True, skip_title=False).sections:
            for name in section.code.lower().split():
                assert (name in prose) != (name in listed), f"{key}: {name}"


def test_index_size_guard(monkeypatch):
    academy = load_academy(ROOT / "academy").academy
    monkeypatch.setattr(academy_mod, "MAX_SEARCH_BYTES", 1024)
    with pytest.raises(SearchIndexError) as info:
        build_academy_search(academy)
    assert info.value.code is ErrorCode.SEARCH_INDEX
    assert info.value.details["limit"] == 1024
