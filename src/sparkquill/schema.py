"""Deck validation: the one accepted format, ``sparkquill.deck/1``.

The canonical definition is ``schema/deck.schema.json``. This module and
``web/assets/js/core/schema.js`` implement the same rules, and the shared
fixtures in ``tests/fixtures/`` are run through both so they cannot drift.

Validation never trusts its input. It reports *every* problem it finds as
``DeckValidationError.issues`` (``{"path", "message"}`` dicts, with the same
paths and messages as the web app) and returns a fresh, normalised copy.
Unknown fields are rejected rather than ignored.
"""
from __future__ import annotations

import re
import unicodedata
from types import MappingProxyType
from typing import Any, Callable

from .errors import DeckValidationError, ErrorCode, QuestionValidationError

DECK_SCHEMA = "sparkquill.deck/1"
CATALOG_SCHEMA = "sparkquill.catalog/1"
QUESTION_TYPES = ("multiple-choice", "true-false", "multi-select")
DIFFICULTIES = ("entry", "intermediate", "advanced", "expert")

LIMITS = MappingProxyType({
    "maxQuestions": 1000,
    "minChoices": 2,
    "maxChoices": 8,
    "maxTitle": 120,
    "maxDescription": 600,
    "maxPrompt": 4000,
    "maxCode": 8000,
    "maxChoiceText": 1000,
    "maxExplanation": 4000,
    "maxCategory": 80,
    "maxTags": 12,
    "maxTag": 32,
})

DECK_KEYS = ("$schema", "schema", "id", "title", "description", "tags", "questions")
QUESTION_KEYS = ("id", "type", "prompt", "code", "choices", "answer", "category", "difficulty", "explanation")
CHOICE_KEYS = ("id", "text")

SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
ITEM_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
_CATALOG_FILE = re.compile(r"^[a-z0-9-]+\.json$")

Issue = dict  # {"path": str, "message": str}
Adder = Callable[[str, str], None]


def js_length(text: str) -> int:
    """Length as JavaScript counts it (UTF-16 code units), so limits match the web app."""
    return len(text.encode("utf-16-le")) // 2


def _js_trim(text: str) -> str:
    return text.strip()


def slugify(text: object) -> str:
    """Turn any title into a safe deck id."""
    value = unicodedata.normalize("NFKD", str(text if text is not None else "")).lower()
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")[:64].rstrip("-")
    return value or "deck"


def answer_ids(question: dict[str, Any]) -> list[str]:
    """The correct choice ids of a question, always as a list."""
    answer = question["answer"]
    return list(answer) if isinstance(answer, list) else [answer]


def _is_obj(value: object) -> bool:
    return isinstance(value, dict)


def _unknown_keys(obj: dict, allowed: tuple[str, ...], path: str, add: Adder) -> None:
    for key in obj:
        if key not in allowed:
            add(key if path == "deck" else f"{path}.{key}", "is not a SparkQuill field")


def _text(value: object, path: str, limit: int, add: Adder, required: bool, keep_whitespace: bool = False) -> str:
    if value is None or value == "":
        if required:
            add(path, "is required")
        return ""
    if not isinstance(value, str):
        add(path, "must be a string")
        return ""
    if keep_whitespace:
        cleaned = re.sub(r"^\n+", "", value.rstrip())
    else:
        cleaned = _js_trim(value)
    if required and not cleaned:
        add(path, "must not be blank")
    if js_length(cleaned) > limit:
        add(path, f"must be at most {limit} characters")
    return cleaned


def check_question(raw: object, path: str = "question") -> tuple[dict[str, Any] | None, list[Issue]]:
    """Validate and normalise one question. Returns ``(question or None, issues)``."""
    issues: list[Issue] = []

    def add(p: str, message: str) -> None:
        issues.append({"path": p, "message": message})

    if not _is_obj(raw):
        add(path, "must be an object")
        return None, issues
    assert isinstance(raw, dict)

    _unknown_keys(raw, QUESTION_KEYS, path, add)
    qid = raw["id"].strip() if isinstance(raw.get("id"), str) else ""
    if not ITEM_ID.match(qid):
        add(f"{path}.id", 'must be 1-40 letters, digits, "-" or "_"')

    qtype = raw.get("type")
    if qtype not in QUESTION_TYPES:
        add(f"{path}.type", f"must be one of {', '.join(QUESTION_TYPES)}")

    prompt = _text(raw.get("prompt"), f"{path}.prompt", LIMITS["maxPrompt"], add, True)
    code = _text(raw.get("code"), f"{path}.code", LIMITS["maxCode"], add, False, keep_whitespace=True)
    explanation = _text(raw.get("explanation"), f"{path}.explanation", LIMITS["maxExplanation"], add, False)
    category = _text(raw.get("category"), f"{path}.category", LIMITS["maxCategory"], add, False)

    difficulty = None
    if raw.get("difficulty") not in (None, ""):
        difficulty = raw["difficulty"] if raw["difficulty"] in DIFFICULTIES else None
        if not difficulty:
            add(f"{path}.difficulty", f"must be one of {', '.join(DIFFICULTIES)}")

    choices: list[dict[str, str]] = []
    raw_choices = raw.get("choices")
    if not isinstance(raw_choices, list):
        add(f"{path}.choices", "must be an array")
    else:
        if not LIMITS["minChoices"] <= len(raw_choices) <= LIMITS["maxChoices"]:
            add(f"{path}.choices", f"must have {LIMITS['minChoices']}-{LIMITS['maxChoices']} choices")
        seen_ids: set[str] = set()
        seen_text: set[str] = set()
        for i, choice in enumerate(raw_choices[: LIMITS["maxChoices"]]):
            cp = f"{path}.choices[{i}]"
            if not _is_obj(choice):
                add(cp, "must be an object with id and text")
                continue
            _unknown_keys(choice, CHOICE_KEYS, cp, add)
            cid = choice["id"].strip() if isinstance(choice.get("id"), str) else ""
            if not ITEM_ID.match(cid):
                add(f"{cp}.id", 'must be 1-40 letters, digits, "-" or "_"')
            elif cid in seen_ids:
                add(f"{cp}.id", f'duplicate choice id "{cid}"')
            ctext = _text(choice.get("text"), f"{cp}.text", LIMITS["maxChoiceText"], add, True)
            if ctext:
                key = ctext.lower()
                if key in seen_text:
                    add(f"{cp}.text", "duplicate choice text")
                seen_text.add(key)
            seen_ids.add(cid)
            choices.append({"id": cid, "text": ctext})
        if qtype == "true-false" and len(raw_choices) != 2:
            add(f"{path}.choices", "true-false questions need exactly 2 choices")

    answer: Any = ""
    raw_answer = raw.get("answer")
    if qtype == "multi-select":
        if not isinstance(raw_answer, list) or any(not isinstance(a, str) for a in raw_answer):
            add(f"{path}.answer", "multi-select answers must be an array of choice ids")
        else:
            answer = list(dict.fromkeys(a.strip() for a in raw_answer))
            if len(answer) < 2:
                add(f"{path}.answer", "multi-select needs at least 2 correct choices")
            if choices and len(answer) >= len(choices):
                add(f"{path}.answer", "at least one choice must be wrong")
            for a in answer:
                if choices and not any(c["id"] == a for c in choices):
                    add(f"{path}.answer", f'"{a}" is not one of the choice ids')
    else:
        answer = raw_answer.strip() if isinstance(raw_answer, str) else ""
        if isinstance(raw_answer, list):
            add(f"{path}.answer", 'must be one choice id; use type "multi-select" for several')
        elif not answer:
            add(f"{path}.answer", "is required")
        elif choices and not any(c["id"] == answer for c in choices):
            add(f"{path}.answer", f'"{answer}" is not one of the choice ids')

    if issues:
        return None, issues

    question: dict[str, Any] = {"id": qid, "type": qtype, "prompt": prompt, "choices": choices, "answer": answer}
    if code:
        question["code"] = code
    if category:
        question["category"] = category
    if difficulty:
        question["difficulty"] = difficulty
    if explanation:
        question["explanation"] = explanation
    return question, issues


def validate_question(raw: object, path: str = "question") -> dict[str, Any]:
    """Like :func:`check_question` but raises :class:`QuestionValidationError`."""
    question, issues = check_question(raw, path)
    if issues:
        raise QuestionValidationError(f"Question is invalid ({len(issues)} problem(s)).", issues)
    assert question is not None
    return question


def check_deck(raw: object) -> tuple[dict[str, Any] | None, list[Issue]]:
    """Validate a deck without raising. Returns ``(deck or None, issues)``."""
    issues: list[Issue] = []

    def add(path: str, message: str) -> None:
        issues.append({"path": path, "message": message})

    if not _is_obj(raw):
        return None, [{"path": "deck", "message": "must be a JSON object"}]
    assert isinstance(raw, dict)

    if raw.get("schema") != DECK_SCHEMA:
        add("schema", f'must be "{DECK_SCHEMA}"')
    _unknown_keys(raw, DECK_KEYS, "deck", add)
    if "$schema" in raw and not isinstance(raw["$schema"], str):
        add("$schema", "must be a string")

    deck_id = raw["id"].strip() if isinstance(raw.get("id"), str) else ""
    if not SLUG.match(deck_id):
        add("id", 'must be a lowercase slug such as "ccna-routing"')

    title = _text(raw.get("title"), "title", LIMITS["maxTitle"], add, True)
    description = _text(raw.get("description"), "description", LIMITS["maxDescription"], add, False)

    tags: list[str] = []
    if "tags" in raw:
        raw_tags = raw["tags"]
        if not isinstance(raw_tags, list):
            add("tags", "must be an array of strings")
        else:
            if len(raw_tags) > LIMITS["maxTags"]:
                add("tags", f"at most {LIMITS['maxTags']} tags")
            for i, t in enumerate(raw_tags[: LIMITS["maxTags"]]):
                tag = _text(t, f"tags[{i}]", LIMITS["maxTag"], add, True)
                if tag and tag.lower() not in tags:
                    tags.append(tag.lower())

    questions: list[dict[str, Any]] = []
    raw_questions = raw.get("questions")
    if not isinstance(raw_questions, list):
        add("questions", "must be an array")
    elif not raw_questions:
        add("questions", "needs at least one question")
    elif len(raw_questions) > LIMITS["maxQuestions"]:
        add("questions", f"at most {LIMITS['maxQuestions']} questions")
    else:
        seen: set[str] = set()
        for i, q in enumerate(raw_questions):
            question, q_issues = check_question(q, f"questions[{i}]")
            issues.extend(q_issues)
            if question:
                if question["id"] in seen:
                    add(f"questions[{i}].id", f'duplicate question id "{question["id"]}"')
                seen.add(question["id"])
                questions.append(question)

    if issues:
        return None, issues
    deck: dict[str, Any] = {"schema": DECK_SCHEMA, "id": deck_id, "title": title}
    if description:
        deck["description"] = description
    if tags:
        deck["tags"] = tags
    deck["questions"] = questions
    return deck, issues


def validate_deck(raw: object, *, source: str = "deck") -> dict[str, Any]:
    """Validate and normalise a deck, raising :class:`DeckValidationError` with every issue."""
    deck, issues = check_deck(raw)
    if issues:
        if issues == [{"path": "deck", "message": "must be a JSON object"}]:
            raise DeckValidationError(f"{source} is not a SparkQuill deck.", issues, details={"source": source})
        raise DeckValidationError(f"{source} failed validation with {len(issues)} problem(s).", issues,
                                  details={"source": source})
    assert deck is not None
    return deck


def validate_catalog(raw: object) -> dict[str, Any]:
    """Validate a generated catalog (``index.json``)."""
    issues: list[Issue] = []

    def add(path: str, message: str) -> None:
        issues.append({"path": path, "message": message})

    if not _is_obj(raw):
        raise DeckValidationError("Deck catalog is not an object.", [{"path": "catalog", "message": "must be an object"}],
                                  code=ErrorCode.CATALOG_INVALID)
    assert isinstance(raw, dict)
    if raw.get("schema") != CATALOG_SCHEMA:
        add("schema", f'must be "{CATALOG_SCHEMA}"')
    decks = []
    if not isinstance(raw.get("decks"), list):
        add("decks", "must be an array")
    else:
        seen: set[str] = set()
        for i, d in enumerate(raw["decks"]):
            p = f"decks[{i}]"
            if not _is_obj(d):
                add(p, "must be an object")
                continue
            did = d.get("id") if isinstance(d.get("id"), str) else ""
            if not SLUG.match(did):
                add(f"{p}.id", "must be a slug")
            elif did in seen:
                add(f"{p}.id", f'duplicate deck id "{did}"')
            seen.add(did)
            file = d.get("file") if isinstance(d.get("file"), str) else ""
            if not _CATALOG_FILE.match(file):
                add(f"{p}.file", 'must be a plain file name like "ccna-routing.json"')
            title = _text(d.get("title"), f"{p}.title", LIMITS["maxTitle"], add, True)
            decks.append({"id": did, "file": file, "title": title})
    if issues:
        raise DeckValidationError("Deck catalog failed validation.", issues, code=ErrorCode.CATALOG_INVALID)
    return {"schema": CATALOG_SCHEMA, "decks": decks}
