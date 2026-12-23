"""Code over several lines (tests/fixtures/labs/code.json is replayed by the JavaScript tests too)."""
from __future__ import annotations

import json

import pytest

from sparkquill.labcode import indent_problem, needs_more
from sparkquill.labs import LabSession, check_lab, load_labs_dir

from .conftest import ROOT

CODE = json.loads((ROOT / "tests" / "fixtures" / "labs" / "code.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("text", [c["typed"] for c in CODE["blocks"]])
def test_indentation_errors_are_the_ones_python_gives(text):
    try:
        compile(text + "\n", "<stdin>", "exec")
        real = None
    except IndentationError as err:
        real = (err.lineno, err.msg)
    ours = indent_problem(text)
    assert bool(ours) == bool(real)
    if real:
        assert f"line {real[0]}\n" in ours and ours.endswith(f"IndentationError: {real[1]}")


def test_a_published_one_line_answer_never_waits_for_more():
    for _, lab in load_labs_dir(ROOT / "labs").labs:
        for entry in [*lab["objectives"], *lab.get("commands", [])]:
            for line in entry["accept"] if entry.get("match") != "regex" else []:
                if "\n" not in line:
                    assert not needs_more(lab["shell"], line), line
                else:
                    first = line.split("\n")[0]
                    assert needs_more(lab["shell"], first), f"{lab['id']}: the shell would run {first!r} at once"


def test_a_block_is_typed_line_by_line():
    lab, issues = check_lab({"schema": "sparkquill.lab/1", "id": "t", "title": "T", "platform": "any", "shell": "python", "briefing": "x",
                             "objectives": [{"id": "f", "task": "f", "match": "code", "accept": ["def f(n):\n    return n + 1"], "explanation": "ok"}]})
    assert lab, issues
    s = LabSession.create(lab)
    assert s.needs_more("def f(n):") and s.continuation == "... "
    assert "IndentationError" in s.run("def f(n):\nreturn n+1").output
    assert s.run("def f(n):\n  return n+1\n").completed == ["f"]
    assert LabSession.create(lab).run("def f(n): return n + 1").completed == ["f"]
