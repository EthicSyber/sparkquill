"""CSV import and export, for writing questions in a spreadsheet.

Columns (header row required, order free, extra columns rejected)::

    id, type, prompt, code, choice_a … choice_h, answer, category, difficulty, explanation

* ``answer`` is a letter (``B``) or, for multi-select, letters joined by ``|`` (``A|C``).
* ``type`` may be left blank: it becomes ``multi-select`` when ``answer`` has
  several letters, else ``multiple-choice``.
* Blank ``id`` cells get ``q1``, ``q2``… The whole deck is validated at the end,
  so a bad row is reported with its row number.
"""
from __future__ import annotations

import csv
import io
import os
from pathlib import Path
from typing import Any

from .errors import DeckValidationError, ImportExportError
from .files import MAX_FILE_BYTES, write_text_atomic
from .models import Deck
from .schema import DECK_SCHEMA, slugify

LETTERS = "ABCDEFGH"
CHOICE_COLUMNS = [f"choice_{c.lower()}" for c in LETTERS]
COLUMNS = ["id", "type", "prompt", "code", *CHOICE_COLUMNS, "answer", "category", "difficulty", "explanation"]
REQUIRED = {"prompt", "choice_a", "choice_b", "answer"}


def deck_from_csv(path: str | os.PathLike[str], *, title: str | None = None, deck_id: str | None = None,
                  description: str = "", tags: list[str] | tuple[str, ...] = ()) -> Deck:
    p = Path(path)
    if p.stat().st_size > MAX_FILE_BYTES:
        raise ImportExportError(f"{p.name} is too large to import.")
    text = p.read_text(encoding="utf-8-sig")
    name = title or p.stem.replace("_", " ").replace("-", " ").title()
    return deck_from_csv_text(text, title=name, deck_id=deck_id or slugify(name), description=description,
                              tags=tags, source=p.name)


def deck_from_csv_text(text: str, *, title: str, deck_id: str, description: str = "",
                       tags: list[str] | tuple[str, ...] = (), source: str = "CSV") -> Deck:
    reader = csv.DictReader(io.StringIO(text))
    header = [h.strip() for h in (reader.fieldnames or [])]
    unknown = [h for h in header if h not in COLUMNS]
    missing = sorted(REQUIRED - set(header))
    if unknown or missing:
        problems = []
        if unknown:
            problems.append(f"unknown column(s): {', '.join(unknown)}")
        if missing:
            problems.append(f"missing column(s): {', '.join(missing)}")
        raise ImportExportError(f"{source} has the wrong columns: {'; '.join(problems)}.",
                                hint=f"Allowed columns: {', '.join(COLUMNS)}.")
    reader.fieldnames = header
    questions: list[dict[str, Any]] = []
    row_of: list[int] = []
    for n, row in enumerate(reader, start=2):
        row = {k: (v or "").strip() if k != "code" else (v or "") for k, v in row.items() if k}
        if not any(row.values()):
            continue
        choices = [{"id": LETTERS[i], "text": row[col]} for i, col in enumerate(CHOICE_COLUMNS)
                   if row.get(col, "")]
        letters = [a.strip().upper() for a in row.get("answer", "").split("|") if a.strip()]
        qtype = row.get("type") or ("multi-select" if len(letters) > 1 else "multiple-choice")
        q: dict[str, Any] = {
            "id": row.get("id") or f"q{len(questions) + 1}",
            "type": qtype,
            "prompt": row.get("prompt", ""),
            "choices": choices,
            "answer": letters if qtype == "multi-select" else (letters[0] if letters else ""),
        }
        for key in ("code", "category", "difficulty", "explanation"):
            if row.get(key, "").strip():
                q[key] = row[key]
        questions.append(q)
        row_of.append(n)
    data: dict[str, Any] = {"schema": DECK_SCHEMA, "id": deck_id, "title": title, "questions": questions}
    if description:
        data["description"] = description
    if tags:
        data["tags"] = list(tags)
    try:
        return Deck.from_dict(data, source=source)
    except DeckValidationError as err:
        import re
        for issue in err.issues:  # point at spreadsheet rows, not array indexes
            m = re.match(r"questions\[(\d+)\](.*)", issue["path"])
            if m and int(m.group(1)) < len(row_of):
                issue["path"] = f"row {row_of[int(m.group(1))]}{m.group(2)}"
        raise


def deck_to_csv_text(deck: Deck) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for q in deck.questions:
        row = {"id": q.id, "type": q.type, "prompt": q.prompt, "code": q.code, "answer": "|".join(q.answer),
               "category": q.category, "difficulty": q.difficulty, "explanation": q.explanation}
        ids = [c.id for c in q.choices]
        if ids != list(LETTERS[: len(ids)]):
            raise ImportExportError(f"Question {q.id} uses choice ids {ids}; CSV needs A, B, C… in order.")
        for i, c in enumerate(q.choices):
            row[CHOICE_COLUMNS[i]] = c.text
        writer.writerow(row)
    return buf.getvalue()


def save_csv(deck: Deck, path: str | os.PathLike[str]) -> Path:
    return write_text_atomic(path, deck_to_csv_text(deck))
