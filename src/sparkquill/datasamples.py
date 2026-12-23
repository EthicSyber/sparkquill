"""The data dashboard's practice files (``web/assets/data/``).

``web/data.html`` opens data files in the browser and comes with practice files,
each with a few questions listed in ``catalog.json``. :func:`check_data_samples`
makes sure every listed file is there, nothing is left over, and each question is
complete. The answers themselves are checked against the real rows by
``tests/js/data.test.mjs``, which uses the page's own readers.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .errors import DataFileError

FORMAT = "sparkquill.data-samples/1"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FROM = ("top", "rows", "measure", "text")
SAMPLE_KEYS = {"id", "file", "title", "kind", "description", "questions"}
QUESTION_TEXT = ("prompt", "hint", "explain")
QUESTION_KEYS = {"id", *QUESTION_TEXT, "answer", "from", "view"}
VIEW_KEYS = {"table", "filters", "search", "group", "bin", "measure", "split"}
#: The practice files load on demand, but keep the site small.
MAX_SAMPLE_BYTES = 500_000


def validate_data_samples(data: Any) -> list[dict[str, str]]:
    """Return the format problems in a parsed ``catalog.json`` (empty when it is fine)."""
    issues: list[dict[str, str]] = []

    def bad(where: str, message: str) -> None:
        issues.append({"path": where, "message": message})

    def text(where: str, item: dict[str, Any], keys: tuple[str, ...]) -> None:
        for key in keys:
            if not isinstance(item.get(key), str) or not item[key].strip():
                bad(f"{where}.{key}", "must be a non-empty string")

    def unique(where: str, item: dict[str, Any], seen: set[str]) -> None:
        value = item.get("id")
        if not isinstance(value, str) or not ID_RE.match(value):
            bad(f"{where}.id", "must be a lowercase slug like 'game-sales'")
        elif value in seen:
            bad(f"{where}.id", f"duplicate id {value!r}")
        else:
            seen.add(value)

    if not isinstance(data, dict):
        bad("$", "must be an object")
        return issues
    if data.get("format") != FORMAT:
        bad("format", f"must be {FORMAT!r}")
    samples = data.get("samples")
    if not isinstance(samples, list) or not samples:
        bad("samples", "must be a non-empty list")
        return issues
    ids: set[str] = set()
    for i, sample in enumerate(samples):
        where = f"samples[{i}]"
        if not isinstance(sample, dict):
            bad(where, "must be an object")
            continue
        if set(sample) - SAMPLE_KEYS:
            bad(where, f"unknown keys: {', '.join(sorted(set(sample) - SAMPLE_KEYS))}")
        unique(where, sample, ids)
        text(where, sample, ("file", "title", "kind", "description"))
        questions = sample.get("questions")
        if not isinstance(questions, list) or not questions:
            bad(f"{where}.questions", "must be a non-empty list")
            continue
        question_ids: set[str] = set()
        for n, question in enumerate(questions):
            at = f"{where}.questions[{n}]"
            if not isinstance(question, dict):
                bad(at, "must be an object")
                continue
            if set(question) - QUESTION_KEYS:
                bad(at, f"unknown keys: {', '.join(sorted(set(question) - QUESTION_KEYS))}")
            unique(at, question, question_ids)
            text(at, question, QUESTION_TEXT)
            answer = question.get("answer")
            if isinstance(answer, bool) or not isinstance(answer, (str, int, float)) or answer == "":
                bad(f"{at}.answer", "must be text or a number")
            if question.get("from") not in FROM:
                bad(f"{at}.from", f"must be one of {', '.join(FROM)}")
            view = question.get("view")
            if not isinstance(view, dict):
                bad(f"{at}.view", "must be an object")
            elif set(view) - VIEW_KEYS:
                bad(f"{at}.view", f"unknown keys: {', '.join(sorted(set(view) - VIEW_KEYS))}")
    return issues


def load_data_samples(path: Path) -> dict[str, Any]:
    """Read and validate ``catalog.json``; raise :class:`DataFileError` listing every problem."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise DataFileError(f"Could not read {path.name}.", [{"path": path.name, "message": str(err)}]) from err
    issues = validate_data_samples(data)
    if issues:
        raise DataFileError(f"{path.name} is not a valid list of practice files.", issues)
    return data


def check_data_samples(folder: Path) -> list[str]:
    """Every problem with the practice files, one line each, for ``sparkquill check``."""
    where = "web/assets/data"
    try:
        data = load_data_samples(folder / "catalog.json")
    except DataFileError as err:
        return [f"{where}/catalog.json: {i['path']}: {i['message']}" for i in err.issues]
    listed = {sample["file"] for sample in data["samples"]}
    present = {p.name for p in folder.iterdir()} - {"catalog.json"}
    problems = [f"{where}/{name} is listed in catalog.json but missing" for name in sorted(listed - present)]
    problems += [f"{where}/{name} is not listed in catalog.json" for name in sorted(present - listed)]
    problems += [f"{where}/{name} is over {MAX_SAMPLE_BYTES:,} bytes" for name in sorted(listed & present)
                 if (folder / name).stat().st_size > MAX_SAMPLE_BYTES]
    return problems


__all__ = ["FORMAT", "check_data_samples", "load_data_samples", "validate_data_samples"]
