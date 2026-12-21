"""The SQL console: exercise file, model solutions, the shop database and the page's CSP."""
import json
import re
import sqlite3

import pytest

from sparkquill.build import SQL_CONSOLE_CSP, Project, check_project
from sparkquill.errors import SqlConsoleError
from sparkquill.sqlconsole import check_sql_exercises, load_sql_exercises, run_solution, validate_sql_exercises
from tests.conftest import ROOT

SQL_DIR = ROOT / "web" / "assets" / "sql"
EXERCISES = SQL_DIR / "exercises.json"
SHOP = SQL_DIR / "shop.sql"
REFERENCE = {p.stem.split("-", 1)[1] for p in (ROOT / "academy" / "sql-reference").glob("[0-9]*.md")}
needs_strict = pytest.mark.skipif(sqlite3.sqlite_version_info < (3, 37), reason="STRICT tables need SQLite 3.37+")


def test_the_real_exercises_are_valid_and_every_solution_runs():
    assert check_sql_exercises(EXERCISES, SHOP, REFERENCE) == []
    data = load_sql_exercises(EXERCISES)
    assert len(data["exercises"]) == 16


@needs_strict
def test_every_solution_returns_rows_and_ordered_ones_sort():
    shop = SHOP.read_text(encoding="utf-8")
    for ex in load_sql_exercises(EXERCISES)["exercises"]:
        columns, rows = run_solution(shop, ex["solution"])
        assert columns and rows, ex["id"]
        if ex["ordered"]:
            assert "order by" in ex["solution"].lower(), ex["id"]


def test_shop_sql_matches_the_sample_database_page():
    """The console's database is the one the SQL reference documents: same schema, same rows."""
    page = (ROOT / "academy" / "sql-reference" / "05-sample-database.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```sql\n(.*?)```", page, re.S)
    sqlite_schema = next(b for b in blocks if "STRICT" in b)
    data = next(b for b in blocks if b.startswith("INSERT INTO customers"))
    squash = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731
    assert squash(SHOP.read_text(encoding="utf-8")) == squash(sqlite_schema + data)


def test_validation_lists_every_problem():
    bad = {"format": "nope", "database": "other.sql", "exercises": [
        {"id": "Bad Id", "title": "", "topic": "t", "prompt": "p", "hint": "h", "solution": "SELECT 1", "ordered": "yes"},
        {"id": "a", "title": "t", "topic": "t", "prompt": "p", "hint": "h", "solution": "SELECT 1", "ordered": True,
         "reference": "no-such-page", "extra": 1},
        {"id": "a", "title": "t", "topic": "t", "prompt": "p", "hint": "h", "solution": "SELECT 1", "ordered": False},
    ]}
    issues = {(i["path"], i["message"]) for i in validate_sql_exercises(bad, REFERENCE)}
    assert ("format", "must be 'sparkquill.sql-exercises/1'") in issues
    assert ("database", "must be 'shop.sql'") in issues
    assert ("exercises[0].id", "must be a lowercase slug like 'orders-by-status'") in issues
    assert ("exercises[0].title", "must be a non-empty string") in issues
    assert ("exercises[0].ordered", "must be true or false") in issues
    assert ("exercises[1].solution", "an ordered exercise needs ORDER BY in its solution") in issues
    assert ("exercises[1].reference", "no SQL reference page called 'no-such-page'") in issues
    assert ("exercises[1]", "unknown keys: extra") in issues
    assert ("exercises[2].id", "duplicate id 'a'") in issues


def test_load_raises_the_toolkit_error(tmp_path):
    f = tmp_path / "exercises.json"
    f.write_text("{not json", encoding="utf-8")
    with pytest.raises(SqlConsoleError) as info:
        load_sql_exercises(f)
    assert info.value.code.value == "SQ_SQL_CONSOLE"


@needs_strict
def test_check_reports_a_broken_solution(project):
    f = project / "web" / "assets" / "sql" / "exercises.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    data["exercises"][0]["solution"] = "SELECT nme FROM products;"
    data["exercises"][1]["solution"] = "SELECT name FROM products WHERE price < 0;"
    f.write_text(json.dumps(data), encoding="utf-8")
    problems, _ = check_project(Project(project))
    assert ("web/assets/sql/exercises.json: exercises[0] (every-product): solution fails: no such column: nme"
            in problems)
    assert "web/assets/sql/exercises.json: exercises[1] (under-thirty): solution returns no rows" in problems


def test_sql_page_must_use_exactly_its_csp(project):
    page = project / "web" / "sql.html"
    text = page.read_text(encoding="utf-8")
    assert f'content="{SQL_CONSOLE_CSP}"' in text
    assert "'unsafe-eval'" not in SQL_CONSOLE_CSP and "unsafe-inline" not in SQL_CONSOLE_CSP
    page.write_text(text.replace("'wasm-unsafe-eval'", "'wasm-unsafe-eval' 'unsafe-eval'"), encoding="utf-8")
    other = project / "web" / "about.html"
    other.write_text(other.read_text(encoding="utf-8").replace("script-src 'self'", "script-src 'self' 'wasm-unsafe-eval'"),
                     encoding="utf-8")
    problems, _ = check_project(Project(project))
    assert "web/sql.html: the SQL console must use exactly SQL_CONSOLE_CSP (see sparkquill.build)" in problems
    assert "web/about.html: CSP must not allow unsafe-inline or unsafe-eval" in problems


def test_vendored_engine_ships_with_its_licence():
    vendor = ROOT / "web" / "assets" / "vendor" / "sql.js"
    assert sorted(p.name for p in vendor.iterdir()) == ["LICENSE.txt", "VENDOR.txt", "sql-wasm.js", "sql-wasm.wasm"]
    assert "Copyright (c) 2017 sql.js authors" in (vendor / "LICENSE.txt").read_text(encoding="utf-8")
    page = (ROOT / "web" / "sql.html").read_text(encoding="utf-8")
    assert 'href="assets/vendor/sql.js/LICENSE.txt"' in page


def test_lesson_links_to_the_console_name_real_exercises():
    ids = {e["id"] for e in load_sql_exercises(EXERCISES)["exercises"]}
    for md in (ROOT / "academy").rglob("*.md"):
        for frag in re.findall(r"\(/sql-console#([^)\s]+)\)", md.read_text(encoding="utf-8")):
            assert frag in ids, f"{md.relative_to(ROOT)} links to unknown SQL exercise {frag}"
