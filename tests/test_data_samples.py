"""The data dashboard's practice files: the list, the files themselves, the build checks and the page's CSP."""
from __future__ import annotations

import json
import re

import pytest

from sparkquill.build import SQL_CONSOLE_CSP, Project, check_project
from sparkquill.datasamples import check_data_samples, load_data_samples, validate_data_samples
from sparkquill.errors import DataFileError

from .conftest import ROOT

DATA = ROOT / "web" / "assets" / "data"
#: Documentation ranges (RFC 5737) and private ones; anything else could be someone's real address.
SAFE_IP = re.compile(r"^(10\.|192\.168\.|192\.0\.2\.|198\.51\.100\.|203\.0\.113\.|127\.)")


def test_the_shipped_practice_files_are_fine():
    assert check_data_samples(DATA) == []
    samples = load_data_samples(DATA / "catalog.json")["samples"]
    assert len(samples) == 9 and all(len(s["questions"]) == 3 for s in samples)


@pytest.mark.parametrize("name", ["auth.log", "signins.jsonl", "network-scan.xml"])
def test_practice_files_use_only_safe_addresses(name):
    text = (DATA / name).read_text(encoding="utf-8")
    found = set(re.findall(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", text))
    assert found and not [ip for ip in found if not SAFE_IP.match(ip)]


def test_every_format_problem_is_reported():
    question = {"id": "a", "prompt": "p", "hint": "h", "explain": "e", "answer": 1, "from": "rows", "view": {}}
    good = {"id": "x", "file": "x.csv", "title": "t", "kind": "CSV", "description": "d", "questions": [question]}
    assert validate_data_samples({"format": "sparkquill.data-samples/1", "samples": [good]}) == []
    bad = {**good, "extra": 1, "title": " ", "questions": [{**question, "answer": True, "from": "luck", "view": {"zoom": 1}}, question]}
    issues = {(i["path"], i["message"]) for i in validate_data_samples({"format": "no", "samples": [good, bad]})}
    assert {("format", "must be 'sparkquill.data-samples/1'"), ("samples[1]", "unknown keys: extra"), ("samples[1].id", "duplicate id 'x'"),
            ("samples[1].title", "must be a non-empty string"), ("samples[1].questions[0].answer", "must be text or a number"),
            ("samples[1].questions[0].from", "must be one of top, rows, measure, text"), ("samples[1].questions[0].view", "unknown keys: zoom"),
            ("samples[1].questions[1].id", "duplicate id 'a'")} == issues


def test_a_broken_list_raises_the_toolkit_error(tmp_path):
    f = tmp_path / "catalog.json"
    f.write_text("{", encoding="utf-8")
    with pytest.raises(DataFileError) as info:
        load_data_samples(f)
    assert info.value.code.value == "SQ_DATA_FILE"
    f.write_text(json.dumps({"format": "x", "samples": []}), encoding="utf-8")
    with pytest.raises(DataFileError, match="not a valid list"):
        load_data_samples(f)


def test_the_build_stops_on_missing_stray_and_misplaced_files(project):
    data = project / "web" / "assets" / "data"
    (data / "guild.db").unlink()
    (data / "stray.csv").write_text("a,b\n", encoding="utf-8")
    (data / "tool.exe").write_text("x", encoding="utf-8")
    (project / "web" / "assets" / "loose.csv").write_text("a,b\n", encoding="utf-8")
    problems, _ = check_project(Project(project))
    assert "web/assets/data/guild.db is listed in catalog.json but missing" in problems
    assert "web/assets/data/stray.csv is not listed in catalog.json" in problems
    assert "web/assets/data/tool.exe: file type not allowed in the site" in problems
    assert "web/assets/loose.csv: file type not allowed in the site" in problems


def test_data_page_must_use_exactly_the_sql_console_csp(project):
    page = project / "web" / "data.html"
    text = page.read_text(encoding="utf-8")
    assert f'content="{SQL_CONSOLE_CSP}"' in text
    assert "sql-wasm.js" not in text  # loaded only when a database is opened
    page.write_text(text.replace("'wasm-unsafe-eval'", "'unsafe-eval'"), encoding="utf-8")
    problems, _ = check_project(Project(project))
    assert "web/data.html: the data dashboard must use exactly SQL_CONSOLE_CSP (see sparkquill.build)" in problems


def test_academy_links_name_real_practice_files():
    ids = {s["id"] for s in load_data_samples(DATA / "catalog.json")["samples"]}
    for md in (ROOT / "academy").rglob("*.md"):
        for frag in re.findall(r"\(/data-dashboard#([^)\s]+)\)", md.read_text(encoding="utf-8")):
            assert frag in ids, f"{md.relative_to(ROOT)} links to unknown practice file {frag}"
