"""Reading and writing deck files safely.

* Reads refuse files over :data:`MAX_FILE_BYTES` and report JSON errors with
  their line and column.
* Strict loading accepts only ``sparkquill.deck/1``; legacy files are named
  and pointed at ``sparkquill convert``.
* Writes are atomic (temp file + rename) and deterministic (2-space indent,
  trailing newline, key order as in the schema), so diffs stay clean.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import (DeckLoadError, DeckValidationError, ErrorCode, ImportExportError, LegacyFormatError,
                     SparkQuillError, StorageError)
from .models import Deck
from .schema import DECK_SCHEMA

MAX_FILE_BYTES = 2 * 1024 * 1024
DECK_FILE_SUFFIX = ".json"


def read_json(path: str | os.PathLike[str], *, lenient: bool = False) -> Any:
    """Read JSON from ``path``. ``lenient`` tolerates trailing commas (legacy files only)."""
    p = Path(path)
    try:
        size = p.stat().st_size
    except FileNotFoundError as err:
        raise DeckLoadError(f"{p} does not exist.", code=ErrorCode.DECK_NOT_FOUND) from err
    except OSError as err:
        raise StorageError(f"Could not read {p}: {err.strerror}.") from err
    if size > MAX_FILE_BYTES:
        raise ImportExportError(f"{p.name} is too large ({size:,} bytes).", code=ErrorCode.IMPORT_TOO_LARGE,
                                hint=f"The limit is {MAX_FILE_BYTES // 1024 // 1024} MB.")
    try:
        text = p.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as err:
        raise ImportExportError(f"{p.name} is not UTF-8 text.", hint="Save the file as UTF-8 and try again.") from err
    except OSError as err:
        raise StorageError(f"Could not read {p}: {err.strerror}.") from err
    return parse_json(text, name=p.name, lenient=lenient)


def parse_json(text: str, *, name: str = "input", lenient: bool = False) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        if lenient:
            import re
            try:
                return json.loads(re.sub(r",(\s*[}\]])", r"\1", text))
            except json.JSONDecodeError:
                pass
        raise DeckLoadError(
            f"{name} is not valid JSON: {err.msg} at line {err.lineno}, column {err.colno}.",
            code=ErrorCode.DECK_PARSE_FAILED,
            hint="Check for a missing or trailing comma near that spot.",
            details={"line": err.lineno, "column": err.colno},
        ) from err


def detect_legacy(raw: Any) -> str | None:
    """Return "ccna" or "quizmodel" for files from the projects SparkQuill replaced."""
    if isinstance(raw, list) and raw and all(isinstance(q, dict) and "question" in q and "answers" in q for q in raw):
        return "quizmodel"
    if isinstance(raw, dict) and "schema" not in raw and raw:
        if all(isinstance(q, dict) and "choices" in q and "answer_key" in q for q in raw.values()):
            return "ccna"
    return None


def ensure_deck_format(raw: Any, name: str) -> None:
    """Refuse anything that isn't even trying to be a SparkQuill deck, with a helpful error."""
    legacy = detect_legacy(raw)
    if legacy:
        label = "CCNA_STUDY" if legacy == "ccna" else "QuizModel"
        raise LegacyFormatError(f"{name} is in the old {label} format.",
                                hint=f"SparkQuill only accepts its own deck format. Convert it first: "
                                     f"sparkquill convert {name}",
                                details={"format": legacy})
    if not isinstance(raw, dict) or raw.get("schema") != DECK_SCHEMA:
        raise LegacyFormatError(f"{name} is not a SparkQuill deck.",
                                hint=f'Deck files must start with "schema": "{DECK_SCHEMA}". See docs/SCHEMA.md.')


def load_deck(path: str | os.PathLike[str], *, check_filename: bool = False) -> Deck:
    """Load and validate one deck file (strict)."""
    p = Path(path)
    raw = read_json(p)
    ensure_deck_format(raw, p.name)
    deck = Deck.from_dict(raw, source=p.name)
    if check_filename and p.name != f"{deck.id}{DECK_FILE_SUFFIX}":
        raise DeckValidationError(f"{p.name} must be named {deck.id}{DECK_FILE_SUFFIX}.",
                                  [{"path": "id", "message": f'file name must match the id "{deck.id}"'}])
    return deck


#: Written at the top of every deck so editors (VS Code etc.) validate as you type.
#: The path works both in the repository (decks/ -> schema/) and in the built site.
SCHEMA_HINT = "../schema/deck.schema.json"


def dumps_deck(deck: Deck | dict[str, Any]) -> str:
    """Serialise a deck the canonical way (validated first)."""
    model = deck if isinstance(deck, Deck) else Deck.from_dict(deck)
    return json.dumps({"$schema": SCHEMA_HINT, **model.to_dict()}, indent=2, ensure_ascii=False) + "\n"


def write_text_atomic(path: str | os.PathLike[str], text: str) -> Path:
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=f".{p.name}.", dir=p.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            os.replace(tmp, p)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
    except OSError as err:
        raise StorageError(f"Could not write {p}: {err.strerror}.") from err
    return p


def save_deck(deck: Deck | dict[str, Any], path: str | os.PathLike[str]) -> Path:
    """Validate and atomically write a deck."""
    return write_text_atomic(path, dumps_deck(deck))


@dataclass
class DirReport:
    """Result of checking a decks folder."""

    decks: list[tuple[Path, Deck]]
    errors: list[tuple[Path, SparkQuillError]]

    @property
    def ok(self) -> bool:
        return not self.errors


ALLOWED_EXTRA_FILES = {"README.md", ".gitkeep"}
#: The folder in ``decks/`` that holds the pictures of questions.
IMAGES_FOLDER = "images"


def load_decks_dir(folder: str | os.PathLike[str]) -> DirReport:
    """Strictly load every deck in a folder.

    Every ``*.json`` must be a valid deck named ``<id>.json``; ids must be
    unique; any other file (except README.md and the ``images`` folder) is an error, so nothing stray is
    ever published.
    """
    root = Path(folder)
    if not root.is_dir():
        raise DeckLoadError(f"{root} is not a folder.", code=ErrorCode.DECK_NOT_FOUND)
    decks: list[tuple[Path, Deck]] = []
    errors: list[tuple[Path, SparkQuillError]] = []
    seen: dict[str, Path] = {}
    for p in sorted(root.iterdir()):
        if p.name in ALLOWED_EXTRA_FILES or (p.name == IMAGES_FOLDER and p.is_dir()):
            continue
        if p.is_dir() or p.suffix != DECK_FILE_SUFFIX or p.name == "index.json":
            errors.append((p, ImportExportError(
                f"{p.name} does not belong in the decks folder.",
                hint="Only <id>.json deck files (and README.md) are allowed here. index.json is generated by the build.")))
            continue
        try:
            deck = load_deck(p, check_filename=True)
        except SparkQuillError as err:
            errors.append((p, err))
            continue
        if deck.id in seen:
            errors.append((p, DeckValidationError(f"Deck id {deck.id!r} is also used by {seen[deck.id].name}.")))
            continue
        seen[deck.id] = p
        decks.append((p, deck))
    return DirReport(decks, errors)
