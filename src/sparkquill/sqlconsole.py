"""The SQL console's exercises (``web/assets/sql/exercises.json``).

``web/sql.html`` runs SQLite in the browser (sql.js, vendored under
``web/assets/vendor/sql.js/``) on the shop database in ``web/assets/sql/shop.sql``.
Each exercise has a model ``solution``; the page marks an answer right when it
returns the same rows as the solution. :func:`check_sql_exercises` makes sure the
file is well formed and that every solution runs and returns rows, using the
``sqlite3`` module from the standard library, so a broken exercise fails the build
instead of the learner.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from .errors import SqlConsoleError

FORMAT = "sparkquill.sql-exercises/1"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TEXT_FIELDS = ("title", "topic", "prompt", "hint", "solution")
#: STRICT tables (3.37) and window functions (3.25) are used by the shop database and the exercises.
MIN_SQLITE = (3, 37, 0)


def load_sql_exercises(path: Path) -> dict[str, Any]:
    """Read and validate the exercise file; raise :class:`SqlConsoleError` listing every problem."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise SqlConsoleError(f"Could not read {path.name}.", [{"path": path.name, "message": str(err)}]) from err
    issues = validate_sql_exercises(data)
    if issues:
        raise SqlConsoleError(f"{path.name} is not a valid exercise file.", issues)
    return data


def validate_sql_exercises(data: Any, reference_pages: Iterable[str] | None = None) -> list[dict[str, str]]:
    """Return the format problems in ``data`` (empty when it is fine).

    ``reference_pages`` is the set of slugs on the SQL reference shelf; when given,
    every ``reference`` must name one of them.
    """
    issues: list[dict[str, str]] = []

    def bad(where: str, message: str) -> None:
        issues.append({"path": where, "message": message})

    if not isinstance(data, dict):
        bad("$", "must be an object")
        return issues
    if data.get("format") != FORMAT:
        bad("format", f"must be {FORMAT!r}")
    if data.get("database") != "shop.sql":
        bad("database", "must be 'shop.sql'")
    exercises = data.get("exercises")
    if not isinstance(exercises, list) or not exercises:
        bad("exercises", "must be a non-empty list")
        return issues
    pages = set(reference_pages) if reference_pages is not None else None
    seen: set[str] = set()
    for i, ex in enumerate(exercises):
        where = f"exercises[{i}]"
        if not isinstance(ex, dict):
            bad(where, "must be an object")
            continue
        extra = set(ex) - {"id", *TEXT_FIELDS, "ordered", "reference"}
        if extra:
            bad(where, f"unknown keys: {', '.join(sorted(extra))}")
        ex_id = ex.get("id")
        if not isinstance(ex_id, str) or not ID_RE.match(ex_id):
            bad(f"{where}.id", "must be a lowercase slug like 'orders-by-status'")
        elif ex_id in seen:
            bad(f"{where}.id", f"duplicate id {ex_id!r}")
        else:
            seen.add(ex_id)
        for key in TEXT_FIELDS:
            if not isinstance(ex.get(key), str) or not ex[key].strip():
                bad(f"{where}.{key}", "must be a non-empty string")
        if not isinstance(ex.get("ordered"), bool):
            bad(f"{where}.ordered", "must be true or false")
        elif ex["ordered"] and isinstance(ex.get("solution"), str) and "order by" not in ex["solution"].lower():
            bad(f"{where}.solution", "an ordered exercise needs ORDER BY in its solution")
        ref = ex.get("reference")
        if ref is not None:
            if not isinstance(ref, str) or not ID_RE.match(ref):
                bad(f"{where}.reference", "must be a page slug on the SQL reference shelf")
            elif pages is not None and ref not in pages:
                bad(f"{where}.reference", f"no SQL reference page called {ref!r}")
    return issues


def run_solution(shop_sql: str, solution: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Run ``solution`` on a fresh copy of the shop database; return ``(columns, rows)``."""
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(shop_sql)
        cur = db.execute(solution)
        columns = [d[0] for d in cur.description or ()]
        return columns, cur.fetchall()
    finally:
        db.close()


def check_sql_exercises(exercises_file: Path, shop_file: Path, reference_pages: Iterable[str] | None = None) -> list[str]:
    """Problems with the SQL console files, as strings for ``sparkquill check``."""
    where = "web/assets/sql"
    if not shop_file.is_file():
        return [f"{where}/shop.sql is missing (the SQL console loads it)"]
    try:
        data = json.loads(exercises_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return [f"{where}/exercises.json: {err}"]
    problems = [f"{where}/exercises.json: {i['path']}: {i['message']}"
                for i in validate_sql_exercises(data, reference_pages)]
    if problems or sqlite3.sqlite_version_info < MIN_SQLITE:
        return problems  # an older SQLite can't run the shop database; the format checks still ran
    shop_sql = shop_file.read_text(encoding="utf-8")
    for i, ex in enumerate(data["exercises"]):
        try:
            columns, rows = run_solution(shop_sql, ex["solution"])
        except sqlite3.Error as err:
            problems.append(f"{where}/exercises.json: exercises[{i}] ({ex['id']}): solution fails: {err}")
            continue
        if not columns or not rows:
            problems.append(f"{where}/exercises.json: exercises[{i}] ({ex['id']}): solution returns no rows")
    return problems


__all__ = ["FORMAT", "check_sql_exercises", "load_sql_exercises", "run_solution", "validate_sql_exercises"]
