"""CSV import and export, for writing questions in a spreadsheet.

Columns (header row required, order free, extra columns rejected)::

    id, type, prompt, code, image, image_alt, graph, choice_a … choice_h, pair_a … pair_h, decoys, answer,
    shell, accept, match, form, tolerance, case_sensitive, language, multiline, example,
    category, difficulty, lesson, time_limit, explanation

* ``answer`` is a letter (``B``) or, for multi-select, letters joined by ``|`` (``A|C``).
  For ``ordering`` it names every choice in the right order (``C|A|B``).
* ``matching`` rows leave ``answer`` blank and put the option each choice goes with in ``pair_a`` …
  ``pair_h``. ``decoys`` holds extra options, each on its own line.
* Typed-answer (``command``) rows leave the choices and ``answer`` blank and put
  each accepted answer on its own line inside the ``accept`` cell.
  ``case_sensitive`` is ``true``, ``false`` or blank (the match mode's default).
  With ``multiline`` set to ``true`` an answer takes several lines: a line that says ``---`` parts one
  answer from the next. ``example`` is a readable answer to show for a ``regex`` question.
* ``image`` names a picture in ``decks/images`` and ``image_alt`` says in words what it shows.
* ``graph`` holds a graph as lines of text (docs/MATH.md). ``form`` and ``tolerance`` go with ``match`` set to ``math``.
* ``type`` may be left blank: it becomes ``command`` when ``accept`` is filled,
  ``multi-select`` when ``answer`` has several letters, else ``multiple-choice``.
* ``lesson`` is an optional briefing shown before the question; ``time_limit``
  is an optional whole number of seconds.
* Blank ``id`` cells get ``q1``, ``q2``… The whole deck is validated at the end,
  so a bad row is reported with its row number.
"""
from __future__ import annotations

import csv
import io
import math
import os
import re
from pathlib import Path
from typing import Any

from .errors import DeckValidationError, ImportExportError
from .files import MAX_FILE_BYTES, write_text_atomic
from .models import Deck
from .schema import DECK_SCHEMA, slugify

LETTERS = "ABCDEFGH"
CHOICE_COLUMNS = [f"choice_{c.lower()}" for c in LETTERS]
PAIR_COLUMNS = [f"pair_{c.lower()}" for c in LETTERS]
COMMAND_COLUMNS = ["shell", "accept", "match", "form", "tolerance", "case_sensitive", "language", "multiline", "example"]
COLUMNS = ["id", "type", "prompt", "code", "image", "image_alt", "graph", *CHOICE_COLUMNS, *PAIR_COLUMNS, "decoys", "answer", *COMMAND_COLUMNS,
           "category", "difficulty", "lesson", "time_limit", "explanation"]
REQUIRED = {"prompt"}
_BOOL = {"true": True, "yes": True, "1": True, "false": False, "no": False, "0": False}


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
        row = {k: (v or "").strip() if k not in ("code", "graph") else (v or "") for k, v in row.items() if k}
        if not any(row.values()):
            continue
        accept = [a for a in row.get("accept", "").splitlines() if a.strip()]
        multiline = row.get("multiline", "")
        if _BOOL.get(multiline.lower()):
            parts = re.split(r"^[ \t]*---[ \t]*$", row.get("accept", ""), flags=re.M)
            accept = [a.strip("\n") for a in parts if a.strip()]
        if row.get("type") == "command" or (not row.get("type") and accept):
            q: dict[str, Any] = {"id": row.get("id") or f"q{len(questions) + 1}", "type": "command",
                 "prompt": row.get("prompt", ""), "accept": accept}
            for key in ("shell", "match", "form", "language", "example"):
                if row.get(key, ""):
                    q[key] = row[key]
            if row.get("tolerance", ""):
                q["tolerance"] = _number(row["tolerance"])
            cs = row.get("case_sensitive", "")
            if cs:
                q["caseSensitive"] = _BOOL.get(cs.lower(), cs)  # anything else is reported by the validator
            if multiline:
                q["multiline"] = _BOOL.get(multiline.lower(), multiline)
            _common(q, row)
            stray = [k for k in (*CHOICE_COLUMNS, *PAIR_COLUMNS, "decoys", "answer") if row.get(k, "")]
            if stray:
                q["choices"] = []  # makes the validator say choices are not used by command questions
            questions.append(q)
            row_of.append(n)
            continue
        choices = [{"id": LETTERS[i], "text": row.get(col, ""), **({"pair": row[pair]} if row.get(pair, "") else {})}
                   for i, (col, pair) in enumerate(zip(CHOICE_COLUMNS, PAIR_COLUMNS)) if row.get(col, "") or row.get(pair, "")]
        letters = [a.strip().upper() for a in row.get("answer", "").split("|") if a.strip()]
        qtype = row.get("type") or ("multi-select" if len(letters) > 1 else "multiple-choice")
        q = {
            "id": row.get("id") or f"q{len(questions) + 1}",
            "type": qtype,
            "prompt": row.get("prompt", ""),
            "choices": choices,
            "answer": letters if qtype in ("multi-select", "ordering") else (letters[0] if letters else ""),
        }
        if qtype == "matching" and not letters:
            del q["answer"]
        if row.get("decoys", ""):
            q["decoys"] = [d for d in row["decoys"].splitlines() if d.strip()]
        for key in COMMAND_COLUMNS:
            if row.get(key, ""):
                q[{"case_sensitive": "caseSensitive"}.get(key, key)] = row[key]  # reported as not allowed
        _common(q, row)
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
        for issue in err.issues:  # point at spreadsheet rows, not array indexes
            m = re.match(r"questions\[(\d+)\](.*)", issue["path"])
            if m and int(m.group(1)) < len(row_of):
                issue["path"] = f"row {row_of[int(m.group(1))]}{m.group(2)}"
        raise


def _number(text: str) -> float | str:
    """A number, or the text as it is, so the validator reports it."""
    try:
        value = float(text)
    except ValueError:
        return text
    return value if math.isfinite(value) else text


def _common(q: dict[str, Any], row: dict[str, str]) -> None:
    """Columns shared by every question type."""
    for key in ("code", "graph", "category", "difficulty", "lesson", "explanation"):
        if row.get(key, "").strip():
            q[key] = row[key]
    if row.get("image", "") or row.get("image_alt", ""):
        q["image"] = {"file": row.get("image", ""), "alt": row.get("image_alt", "")}
    limit = row.get("time_limit", "")
    if limit:
        q["timeLimit"] = int(limit) if limit.isdigit() else limit  # anything else is reported by the validator


def deck_to_csv_text(deck: Deck) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for q in deck.questions:
        row = {"id": q.id, "type": q.type, "prompt": q.prompt, "code": q.code, "image": q.image, "image_alt": q.image_alt, "graph": q.graph,
               "answer": "|".join(q.answer),
               "category": q.category, "difficulty": q.difficulty, "lesson": q.lesson,
               "time_limit": str(q.time_limit or ""), "explanation": q.explanation}
        if q.is_command:
            row.update(shell=q.shell, accept=("\n---\n" if q.multiline else "\n").join(q.accept), match=q.match,
                       form="" if q.form == "any" else q.form, tolerance=str(q.tolerance or ""),
                       language=q.language, multiline="true" if q.multiline else "", example=q.example,
                       case_sensitive="" if q.case_sensitive is None else str(q.case_sensitive).lower())
            writer.writerow(row)
            continue
        ids = [c.id for c in q.choices]
        if ids != list(LETTERS[: len(ids)]):
            raise ImportExportError(f"Question {q.id} uses choice ids {ids}; CSV needs A, B, C… in order.")
        for i, c in enumerate(q.choices):
            row[CHOICE_COLUMNS[i]] = c.text
            row[PAIR_COLUMNS[i]] = c.pair
        row["decoys"] = "\n".join(q.decoys)
        writer.writerow(row)
    return buf.getvalue()


def save_csv(deck: Deck, path: str | os.PathLike[str]) -> Path:
    return write_text_atomic(path, deck_to_csv_text(deck))
