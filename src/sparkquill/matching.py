"""Checking typed answers for ``command`` questions.

Mirrors ``web/assets/js/core/matching.js`` exactly. ``tests/fixtures/matching.json``
(written by ``scripts/make_fixtures.py``) is checked by both test suites, so a
typed answer is right or wrong in the same way in the terminal and the browser.

Modes
-----
``command``  (default) whitespace runs collapse to one space; case-insensitive.
``abbrev``   like ``command``, and each word may be shortened IOS-style to a prefix
             of at least 2 letters ("sh ip int br" = "show ip interface brief").
             Words containing digits or symbols must be typed in full.
``code``     whitespace is ignored next to punctuation ("print( 'hi' )" = "print('hi')"),
             text inside quotes is kept exactly; case-sensitive.
``exact``    only the ends are trimmed; case-sensitive.
``regex``    each accepted answer is a pattern that must match the whole input;
             case-insensitive. Use syntax shared by Python and JavaScript.

Questions have one more mode, which labs don't:

``math``     the answers are read as math, so ``1/2``, ``0.5`` and ``2/4`` are the same. See
             :mod:`sparkquill.mathkit.answer` and :func:`judge`.

``caseSensitive`` on the question overrides the mode's default.

A ``multiline`` answer (a config block, a short script) is compared line by line. Empty lines
don't matter, and in ``abbrev`` neither do lines with only ``!``. In ``code`` a line break is a
space like any other, except in Python, where each line must sit in the same block.
"""
from __future__ import annotations

import re
from typing import Iterable

from .errors import InvalidArgumentError, MathError

MATCH_MODES = ("command", "abbrev", "code", "exact", "regex")
MATH_MODE = "math"
#: The modes of a typed question: those above and ``math``.
QUESTION_MODES = (*MATCH_MODES, MATH_MODE)
DEFAULT_MODE = "command"
CASE_SENSITIVE_DEFAULT = {"command": False, "abbrev": False, "code": True, "exact": True, "regex": False, "math": False}
MAX_INPUT = 1000

# An explicit whitespace set, identical in JavaScript (\s differs between the two).
_WS = "[ \\t\\r\\n\\f\\v\\u00a0]"
_WS_RUN = re.compile(f"{_WS}+")
_WS_EDGES = re.compile(f"^{_WS}+|{_WS}+$")
_WORD = re.compile(r"[A-Za-z0-9_]")
_LETTERS = re.compile(r"^[A-Za-z-]+$")


def case_sensitive_for(mode: str, case_sensitive: bool | None) -> bool:
    return CASE_SENSITIVE_DEFAULT[mode] if case_sensitive is None else bool(case_sensitive)


def trim(text: str) -> str:
    return _WS_EDGES.sub("", text.replace("\r\n", "\n"))


def squash(text: str) -> str:
    """Trim and collapse every whitespace run to a single space."""
    return _WS_RUN.sub(" ", trim(text))


def code_key(text: str) -> str:
    """Drop whitespace that sits next to punctuation; keep quoted text verbatim."""
    src = trim(text)
    out: list[str] = []
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        if ch in "'\"`":
            j = i + 1
            while j < n and src[j] != ch:
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
        elif re.match(_WS, ch):
            j = i
            while j < n and re.match(_WS, src[j]):
                j += 1
            prev = out[-1][-1] if out and out[-1] else ""
            nxt = src[j] if j < n else ""
            if prev and nxt and _WORD.match(prev) and _WORD.match(nxt):
                out.append(" ")
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _fold(text: str, case_sensitive: bool) -> str:
    return text if case_sensitive else text.lower()


def _abbrev_match(typed: str, accepted: str, case_sensitive: bool) -> bool:
    t_words = _fold(squash(typed), case_sensitive).split(" ")
    a_words = _fold(squash(accepted), case_sensitive).split(" ")
    if len(t_words) != len(a_words):
        return False
    for t, a in zip(t_words, a_words):
        if _LETTERS.match(a):
            if not (a.startswith(t) and len(t) >= min(2, len(a))):
                return False
        elif t != a:
            return False
    return True


def _lines(text: str, mode: str) -> list[str]:
    """The lines of an answer that count."""
    rows = [re.sub(f"{_WS}+$", "", line) for line in trim(text).split("\n")]
    return [row for row in rows if row and not (mode == "abbrev" and trim(row) == "!")]


def is_match(typed: str, accept: Iterable[str], mode: str = DEFAULT_MODE, case_sensitive: bool | None = None, *,
             multiline: bool = False, language: str = "") -> bool:
    """True when ``typed`` matches any accepted answer under ``mode``."""
    if mode not in MATCH_MODES:
        raise InvalidArgumentError(f'Unknown match mode "{mode}".', hint=f"Use one of: {', '.join(MATCH_MODES)}.")
    if not isinstance(typed, str) or not trim(typed) or len(typed) > MAX_INPUT:
        return False
    cs = case_sensitive_for(mode, case_sensitive)
    if multiline and mode == "code" and language == "python":
        from .labcode import same_block
        return any(same_block(typed, answer, cs) for answer in accept)
    if multiline and mode in ("command", "abbrev", "exact"):
        rows = _lines(typed, mode)
        def same(line: str, wanted: str) -> bool:
            if mode == "exact":  # indentation counts, as in YAML
                return _fold(line, cs) == _fold(wanted, cs)
            return is_match(line, [wanted], mode, cs)
        return any(len(rows) == len(want) and all(map(same, rows, want))
                   for want in (_lines(answer, mode) for answer in accept))
    for answer in accept:
        if mode == "command":
            ok = _fold(squash(typed), cs) == _fold(squash(answer), cs)
        elif mode == "abbrev":
            ok = _abbrev_match(typed, answer, cs)
        elif mode == "code":
            ok = _fold(code_key(typed), cs) == _fold(code_key(answer), cs)
        elif mode == "exact":
            ok = _fold(trim(typed), cs) == _fold(trim(answer), cs)
        elif mode == "regex":
            ok = re.fullmatch(answer, trim(typed), 0 if cs else re.IGNORECASE) is not None
        else:
            raise InvalidArgumentError(f'Unknown match mode "{mode}".')
        if ok:
            return True
    return False


#: What to say about an answer with the right value that isn't written the way the question asks.
FORM_NOTES = {
    "simplest": "That is equal to the answer, but it is not in its simplest form yet.",
    "expanded": "That is equal to the answer, but it is not multiplied out yet.",
    "factored": "That is equal to the answer, but it is not fully factored yet.",
    "scientific": "That is equal to the answer, but it is not in scientific notation yet.",
    "split": "That is equal to the answer, but it can still be taken apart.",
    "joined": "That is equal to the answer, but it is not written as one function yet.",
    "general": "That is one answer, but there are more, and one letter covers them all: + C.",
    "inside": "That means the same. Now write it without arrows, and with not only right in front of a letter.",
}


def judge(typed: str, accept: Iterable[str], form: str = "any", tolerance: float = 0) -> str:
    """``right``, ``form`` (the right value, written another way than asked) or ``wrong`` for a ``math`` answer.
    Raises a :class:`MathError` when ``typed`` can't be read."""
    from .mathkit.answer import best_check
    return best_check(typed, list(accept), form, tolerance)


def is_math_match(typed: str, accept: Iterable[str], form: str = "any", tolerance: float = 0) -> bool:
    try:
        return judge(typed, accept, form, tolerance) == "right"
    except MathError:
        return False


def regex_problem(pattern: str) -> str | None:
    """Why a regex can't be used, or None. Rejects syntax JavaScript reads differently."""
    if re.search(r"\(\?P|\(\?#|\\[AZz]|\(\?[aiLmsux-]+[:)]", pattern):
        return "uses Python-only regex syntax"
    if re.search(r"\(\?<[=!]", pattern) is None and re.search(r"\(\?<[A-Za-z]", pattern):
        return "named groups are not allowed"
    try:
        re.compile(pattern)
    except re.error:
        return "is not a valid regular expression"
    return None
