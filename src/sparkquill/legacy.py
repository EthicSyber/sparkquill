"""Convert question files from the projects SparkQuill replaced.

1. **CCNA_STUDY**: ``{"Q1": {type, category, text, choices: {"A": ...}, answer_key, difficulty, explanation}}``
2. **QuizModel**: ``[{type, difficulty, category, "sub-category", question, correct_answer, answers: [...]}]``

Conversion is the *only* place these formats are accepted; deck folders,
the build and the web app's import all refuse them. Every automatic repair is
returned in ``fixes`` so nothing changes silently.

.. deprecated:: 1.6.0
   Every old question is already in ``decks/``. :func:`convert` (and the
   ``sparkquill convert`` command) still work in 1.x but warn, and are removed
   in 2.0.
"""
from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, field
from typing import Any

from .errors import LegacyFormatError
from .files import detect_legacy
from .models import Deck
from .schema import DECK_SCHEMA, slugify

LETTERS = "ABCDEFGH"

DIFFICULTY_ALIASES = {
    "easy": "entry", "beginner": "entry", "entry": "entry",
    "medium": "intermediate", "intermediate": "intermediate",
    "hard": "advanced", "advanced": "advanced",
    "expert": "expert",
}


def normalise_difficulty(value: object) -> str | None:
    """Map loose labels ("Easy", "Hard") onto the four tiers. Conversion only."""
    if value in (None, ""):
        return None
    return DIFFICULTY_ALIASES.get(str(value).strip().lower())


@dataclass
class Conversion:
    deck: Deck
    format: str
    fixes: list[str] = field(default_factory=list)


def split_prompt_and_code(text: object) -> tuple[str, str]:
    """Split an exhibit (device output, tables, lists) out of a prompt.

    The first paragraph plus any trailing paragraphs ending in "?" are the
    prompt; paragraphs in between are the exhibit.
    """
    src = str(text if text is not None else "").replace("\r\n", "\n")
    paragraphs = [p.rstrip() for p in re.split(r"\n[ \t]*\n", src) if p.strip()]
    if len(paragraphs) < 2:
        return (paragraphs[0].strip() if paragraphs else ""), ""
    end = len(paragraphs)
    while end > 1 and re.search(r"\?\s*$", paragraphs[end - 1]):
        end -= 1
    middle, trailing = paragraphs[1:end], paragraphs[end:]
    if not middle:
        return "\n\n".join(paragraphs).strip(), ""
    return "\n\n".join([paragraphs[0], *trailing]).strip(), "\n\n".join(middle)


DEPRECATION = ("sparkquill convert and sparkquill.legacy are deprecated and will be removed in SparkQuill 2.0. "
               "Convert any old CCNA_STUDY or QuizModel files you still have before then.")


def convert(raw: Any, *, title: str, deck_id: str | None = None, description: str = "",
            tags: list[str] | tuple[str, ...] = ()) -> Conversion:
    """Convert parsed legacy JSON into a validated :class:`Deck`. Deprecated: removed in 2.0."""
    warnings.warn(DEPRECATION, DeprecationWarning, stacklevel=2)
    fmt = detect_legacy(raw)
    if fmt is None:
        if isinstance(raw, dict) and raw.get("schema") == DECK_SCHEMA:
            raise LegacyFormatError("This file is already a SparkQuill deck.", hint="Use sparkquill validate instead.")
        raise LegacyFormatError("Unrecognised question file.",
                                hint="sparkquill convert reads CCNA_STUDY and QuizModel files.")
    fixes: list[str] = []
    questions = _from_ccna(raw, fixes) if fmt == "ccna" else _from_quizmodel(raw, fixes)
    data: dict[str, Any] = {"schema": DECK_SCHEMA, "id": deck_id or slugify(title), "title": title,
                            "questions": questions}
    if description:
        data["description"] = description
    if tags:
        data["tags"] = list(tags)
    return Conversion(Deck.from_dict(data, source=title), fmt, fixes)


def _from_ccna(raw: dict[str, Any], fixes: list[str]) -> list[dict[str, Any]]:
    out = []
    for i, (key, q) in enumerate(raw.items()):
        qid = slugify(key) if slugify(key) != "deck" else f"q{i + 1}"
        prompt, code = split_prompt_and_code(q.get("text"))
        if code:
            fixes.append(f"{qid}: moved the exhibit into a code block")
        choices = [{"id": str(cid), "text": str(text)} for cid, text in (q.get("choices") or {}).items()]
        is_tf = bool(re.search(r"true\s*\|?\s*false", str(q.get("type", "")), re.I))
        keys = [k.strip().upper() for k in re.split(r"[,\s]+", str(q.get("answer_key", ""))) if k.strip()]
        multi = len(keys) > 1
        if multi:
            fixes.append(f'{qid}: "{q.get("answer_key")}" became a multi-select question')
        item: dict[str, Any] = {
            "id": qid,
            "type": "multi-select" if multi else ("true-false" if is_tf else "multiple-choice"),
            "prompt": prompt,
            "choices": choices,
            "answer": keys if multi else (keys[0] if keys else ""),
        }
        if code:
            item["code"] = code
        if q.get("category"):
            item["category"] = re.sub(r"\s*\|\s*", " / ", str(q["category"]).strip())
        difficulty = normalise_difficulty(q.get("difficulty"))
        if difficulty:
            item["difficulty"] = difficulty
        elif q.get("difficulty"):
            fixes.append(f'{qid}: dropped unknown difficulty "{q["difficulty"]}"')
        if q.get("explanation"):
            item["explanation"] = str(q["explanation"]).strip()
        out.append(item)
    return out


def _closest_answer(target: str, answers: list[str]) -> str | None:
    """Match "100" to "100 Continue", or "401 Unathorized" to "401 Unauthorized"."""
    t = target.lower()
    if not t:
        return None
    prefix = [a for a in answers if a.lower().startswith(t)]
    if len(prefix) == 1:
        return prefix[0]
    token = t.split()[0]
    same = [a for a in answers if a.lower().split()[:1] == [token]]
    return same[0] if len(same) == 1 else None


def _pretty_category(c: object) -> str:
    text = re.sub(r"\b\w", lambda m: m.group(0).upper(), str(c).replace("_", " ").strip())
    return re.sub(r"\bHttp\b", "HTTP", text)


def _from_quizmodel(raw: list[dict[str, Any]], fixes: list[str]) -> list[dict[str, Any]]:
    out = []
    for i, q in enumerate(raw):
        qid = f"q{i + 1}"
        seen: set[str] = set()
        answers: list[str] = []
        for a in q.get("answers") or []:
            t = str(a).strip()
            if t.lower() in seen:
                fixes.append(f'{qid}: removed duplicate choice "{t}"')
                continue
            seen.add(t.lower())
            answers.append(t)
        correct = str(q.get("correct_answer") or "").strip()
        if correct not in answers:
            match = _closest_answer(correct, answers)
            if match:
                fixes.append(f'{qid}: correct answer "{correct}" matched to choice "{match}"')
                correct = match
        is_tf = len(answers) == 2 and all(re.fullmatch(r"(?i)true|false", a) for a in answers)
        if is_tf:
            answers = sorted(answers, key=lambda a: a.lower() != "true")
        choices = [{"id": LETTERS[n], "text": text} for n, text in enumerate(answers[: len(LETTERS)])]
        answer = next((c["id"] for c in choices if c["text"] == correct), "")
        item: dict[str, Any] = {
            "id": qid,
            "type": "true-false" if is_tf else "multiple-choice",
            "prompt": str(q.get("question") or "").strip(),
            "choices": choices,
            "answer": answer,
        }
        category = q.get("sub-category") or q.get("category")
        if category:
            item["category"] = _pretty_category(category)
        difficulty = normalise_difficulty(q.get("difficulty"))
        if difficulty:
            item["difficulty"] = difficulty
        out.append(item)
    return out
