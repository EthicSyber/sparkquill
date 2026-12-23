"""The speed-run ladders (``web/assets/speedrun/ladders.json``).

``web/speedrun.html`` turns each ladder into a timed run: one command after
another, easiest level first, with a combo multiplier and three lives. The game
itself is ``web/assets/js/core/speedrun.js``. :func:`check_ladders` makes sure the
file is well formed, so a broken rung fails the build instead of the player.
Answers are compared by :mod:`sparkquill.matching`, like a typed quiz answer.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .errors import SpeedrunError
from .labs import SHELLS
from .matching import MATCH_MODES, MAX_INPUT, is_match

FORMAT = "sparkquill.speedrun/1"
LEVELS = (1, 2, 3, 4)
MAX_ACCEPT = 20
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_LADDER_KEYS = {"id", "title", "description", "shell", "prompt", "caseSensitive", "rungs"}
_RUNG_KEYS = {"level", "task", "accept", "match", "prompt", "note"}


def load_ladders(path: Path) -> dict[str, Any]:
    """Read and validate the ladder file; raise :class:`SpeedrunError` listing every problem."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise SpeedrunError(f"Could not read {path.name}.", [{"path": path.name, "message": str(err)}]) from err
    issues = validate_ladders(data)
    if issues:
        raise SpeedrunError(f"{path.name} is not a valid ladder file.", issues)
    return data


def validate_ladders(data: Any) -> list[dict[str, str]]:
    """Return the problems in ``data`` (empty when it is fine)."""
    issues: list[dict[str, str]] = []

    def bad(where: str, message: str) -> None:
        issues.append({"path": where, "message": message})

    def text(obj: dict[str, Any], key: str, where: str) -> None:
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            bad(f"{where}.{key}", "must be a non-empty string")

    if not isinstance(data, dict):
        bad("$", "must be an object")
        return issues
    if data.get("format") != FORMAT:
        bad("format", f'must be "{FORMAT}"')
    ladders = data.get("ladders")
    if not isinstance(ladders, list) or not ladders:
        bad("ladders", "must be a non-empty list")
        return issues
    seen: set[str] = set()
    for i, ladder in enumerate(ladders):
        where = f"ladders[{i}]"
        if not isinstance(ladder, dict):
            bad(where, "must be an object")
            continue
        for key in sorted(set(ladder) - _LADDER_KEYS):
            bad(f"{where}.{key}", "is not allowed")
        ladder_id = ladder.get("id")
        if not isinstance(ladder_id, str) or not ID_RE.match(ladder_id):
            bad(f"{where}.id", "must be a lowercase slug")
        elif ladder_id in seen:
            bad(f"{where}.id", f'duplicate id "{ladder_id}"')
        else:
            seen.add(ladder_id)
        for key in ("title", "description", "prompt"):
            text(ladder, key, where)
        if ladder.get("shell") not in SHELLS:
            bad(f"{where}.shell", f"must be one of {', '.join(SHELLS)}")
        case = ladder.get("caseSensitive")
        if case is not None and not isinstance(case, bool):
            bad(f"{where}.caseSensitive", "must be true or false")
            case = None
        rungs = ladder.get("rungs")
        if not isinstance(rungs, list) or not rungs:
            bad(f"{where}.rungs", "must be a non-empty list")
            continue
        _check_rungs(rungs, case, f"{where}.rungs", bad, text)
    return issues


def _check_rungs(rungs: list[Any], case: bool | None, where: str, bad: Any, text: Any) -> None:
    level = 0
    levels = []
    earlier: list[tuple[int, list[str], str]] = []
    for n, rung in enumerate(rungs):
        at = f"{where}[{n}]"
        if not isinstance(rung, dict):
            bad(at, "must be an object")
            continue
        for key in sorted(set(rung) - _RUNG_KEYS):
            bad(f"{at}.{key}", "is not allowed")
        text(rung, "task", at)
        text(rung, "note", at)
        if "prompt" in rung:
            text(rung, "prompt", at)
        if type(rung.get("level")) is not int or rung["level"] not in LEVELS:
            bad(f"{at}.level", "must be 1, 2, 3 or 4")
        else:
            if rung["level"] < level:
                bad(f"{at}.level", "levels must not go down")
            level = rung["level"]
            levels.append(level)
        mode = rung.get("match", "command")
        if mode not in MATCH_MODES or mode == "regex":
            bad(f"{at}.match", "must be command, abbrev, code or exact")
            continue
        accept = rung.get("accept")
        if (not isinstance(accept, list) or not 1 <= len(accept) <= MAX_ACCEPT
                or not all(isinstance(a, str) and a.strip() and len(a) <= MAX_INPUT and "\n" not in a for a in accept)):
            bad(f"{at}.accept", f"must list 1 to {MAX_ACCEPT} one-line commands")
            continue
        if len({a.strip() for a in accept}) != len(accept):
            bad(f"{at}.accept", "lists the same command twice")
        for other, answers, other_mode in earlier:
            if any(is_match(a, answers, other_mode, case) for a in accept):
                bad(f"{at}.accept", f"shares an answer with rung {other + 1}")
        earlier.append((n, accept, mode))
    if set(levels) != set(LEVELS):
        bad(where, "needs at least one rung on each of the levels 1 to 4")


def check_ladders(path: Path) -> list[str]:
    """Problems with the ladder file, as strings for ``sparkquill check``."""
    try:
        load_ladders(path)
    except SpeedrunError as err:
        return [f"web/assets/speedrun/{path.name}: {i['path']}: {i['message']}" for i in err.issues]
    return []
