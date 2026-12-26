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
from .matching import CASE_SENSITIVE_DEFAULT, DEFAULT_MODE, MATH_MODE, QUESTION_MODES, is_match, is_math_match, regex_problem
from .mathkit.answer import FORMS, answer_problem
from .mathkit.graph import graph_problem
from .mathkit.tex import math_problem

DECK_SCHEMA = "sparkquill.deck/1"
CATALOG_SCHEMA = "sparkquill.catalog/1"
QUESTION_TYPES = ("multiple-choice", "true-false", "multi-select", "command", "ordering", "matching")
CHOICE_TYPES = ("multiple-choice", "true-false", "multi-select", "ordering", "matching")
LANGUAGES = ("cisco-ios", "bash", "powershell", "python", "csharp", "javascript", "html", "css", "sql", "kql", "text")
DIFFICULTIES = ("entry", "intermediate", "advanced", "expert")

LIMITS = MappingProxyType({
    "maxQuestions": 1000,
    "minChoices": 2,
    "maxChoices": 8,
    "minOrdering": 3,
    "maxDecoys": 8,
    "maxDomains": 20,
    "maxAlt": 1000,
    "maxImageName": 80,
    "maxExamMinutes": 600,
    "maxTitle": 120,
    "maxDescription": 600,
    "maxPrompt": 4000,
    "maxCode": 8000,
    "maxGraph": 3000,
    "maxChoiceText": 1000,
    "maxExplanation": 4000,
    "maxCategory": 80,
    "maxTags": 12,
    "maxTag": 32,
    "maxAccept": 20,
    "maxAcceptText": 500,
    "maxShell": 40,
    "maxLesson": 4000,
    "minTimeLimit": 5,
    "maxTimeLimit": 900,
})

DECK_KEYS = ("$schema", "schema", "id", "title", "description", "tags", "exam", "questions")
EXAM_KEYS = ("questions", "minutes", "domains")
DOMAIN_KEYS = ("category", "weight")
QUESTION_KEYS = ("id", "type", "lesson", "prompt", "code", "image", "graph", "choices", "decoys", "answer", "shell", "accept", "match",
                 "form", "tolerance", "caseSensitive", "language", "multiline", "example", "category", "difficulty", "timeLimit", "explanation")
COMMAND_KEYS = ("shell", "accept", "match", "form", "tolerance", "caseSensitive", "language", "multiline", "example")
CHOICE_KEYS = ("id", "text", "pair")

SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
ITEM_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
_CATALOG_FILE = re.compile(r"^[a-z0-9-]+\.json$")
IMAGE_FILE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.(?:svg|png|webp)\Z")
IMAGE_KEYS = ("file", "alt")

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
    """The correct choice ids, always as a list: in order for ``ordering``, empty for ``command`` and ``matching``."""
    answer = question.get("answer", [])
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

    prompt = _math_text(_text(raw.get("prompt"), f"{path}.prompt", LIMITS["maxPrompt"], add, True), f"{path}.prompt", add)
    code = _text(raw.get("code"), f"{path}.code", LIMITS["maxCode"], add, False, keep_whitespace=True)
    image = _check_image(raw["image"], f"{path}.image", add) if "image" in raw else None
    graph = _check_graph(raw.get("graph"), f"{path}.graph", add)
    explanation = _math_text(_text(raw.get("explanation"), f"{path}.explanation", LIMITS["maxExplanation"], add, False), f"{path}.explanation", add)
    category = _text(raw.get("category"), f"{path}.category", LIMITS["maxCategory"], add, False)
    lesson = _math_text(_text(raw.get("lesson"), f"{path}.lesson", LIMITS["maxLesson"], add, False), f"{path}.lesson", add)
    time_limit = check_time_limit(raw.get("timeLimit"), f"{path}.timeLimit", add)

    difficulty = None
    if raw.get("difficulty") not in (None, ""):
        difficulty = raw["difficulty"] if raw["difficulty"] in DIFFICULTIES else None
        if not difficulty:
            add(f"{path}.difficulty", f"must be one of {', '.join(DIFFICULTIES)}")

    choices: list[dict[str, str]] = []
    decoys: list[str] = []
    answer: Any = ""
    command: dict[str, Any] = {}
    if qtype == "command":
        for key in ("choices", "decoys", "answer"):
            if key in raw:
                add(f"{path}.{key}", "is not used by command questions (use accept)")
        command = _check_command(raw, path, add)
    else:
        for key in COMMAND_KEYS:
            if key in raw:
                add(f"{path}.{key}", "is only used by command questions")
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
                ctext = _math_text(_text(choice.get("text"), f"{cp}.text", LIMITS["maxChoiceText"], add, True), f"{cp}.text", add)
                if ctext:
                    key = ctext.lower()
                    if key in seen_text:
                        add(f"{cp}.text", "duplicate choice text")
                    seen_text.add(key)
                seen_ids.add(cid)
                item = {"id": cid, "text": ctext}
                if qtype == "matching":
                    item["pair"] = _math_text(_text(choice.get("pair"), f"{cp}.pair", LIMITS["maxChoiceText"], add, True), f"{cp}.pair", add)
                elif "pair" in choice:
                    add(f"{cp}.pair", "is only used by matching questions")
                choices.append(item)
            if qtype == "true-false" and len(raw_choices) != 2:
                add(f"{path}.choices", "true-false questions need exactly 2 choices")
            if qtype == "ordering" and len(raw_choices) < LIMITS["minOrdering"]:
                add(f"{path}.choices", f"ordering questions need at least {LIMITS['minOrdering']} choices")

        raw_answer = raw.get("answer")
        if qtype != "matching" and "decoys" in raw:
            add(f"{path}.decoys", "is only used by matching questions")
        if qtype == "matching":
            if "answer" in raw:
                add(f"{path}.answer", "is not used by matching questions (give each choice a pair)")
            decoys = _check_decoys(raw, choices, path, add)
        elif qtype == "ordering":
            if not isinstance(raw_answer, list) or any(not isinstance(a, str) for a in raw_answer):
                add(f"{path}.answer", "ordering answers must be an array of choice ids in the right order")
            else:
                answer = [a.strip() for a in raw_answer]
                if choices and sorted(answer) != sorted(c["id"] for c in choices):
                    add(f"{path}.answer", "must name every choice id exactly once")
        elif qtype == "multi-select":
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

    question: dict[str, Any] = {"id": qid, "type": qtype}
    if lesson:
        question["lesson"] = lesson
    question["prompt"] = prompt
    if qtype == "command":
        question.update(command)
    else:
        question["choices"] = choices
        if decoys:
            question["decoys"] = decoys
        if qtype != "matching":
            question["answer"] = answer
    if code:
        question["code"] = code
    if image:
        question["image"] = image
    if graph:
        question["graph"] = graph
    if category:
        question["category"] = category
    if difficulty:
        question["difficulty"] = difficulty
    if time_limit:
        question["timeLimit"] = time_limit
    if explanation:
        question["explanation"] = explanation
    return question, issues


def _check_decoys(raw: dict, choices: list[dict[str, str]], path: str, add: Adder) -> list[str]:
    """The extra options of a matching question, which belong to no choice."""
    out: list[str] = []
    pairs = {c["pair"].lower() for c in choices if c["pair"]}
    raw_decoys = raw.get("decoys")
    if raw_decoys is not None:
        if not isinstance(raw_decoys, list):
            add(f"{path}.decoys", "must be an array of strings")
            return out
        if len(raw_decoys) > LIMITS["maxDecoys"]:
            add(f"{path}.decoys", f"at most {LIMITS['maxDecoys']} decoys")
        for i, d in enumerate(raw_decoys[: LIMITS["maxDecoys"]]):
            text = _text(d, f"{path}.decoys[{i}]", LIMITS["maxChoiceText"], add, True)
            if not text:
                continue
            if text.lower() in pairs:
                add(f"{path}.decoys[{i}]", "is already the pair of a choice")
            elif text.lower() in (o.lower() for o in out):
                add(f"{path}.decoys[{i}]", "duplicate decoy")
            else:
                out.append(text)
    if choices and all(c["pair"] for c in choices) and len(pairs) + len(out) < 2:
        add(f"{path}.choices", "matching questions need at least 2 different options")
    return out


def check_time_limit(value: object, path: str, add: Adder) -> int | None:
    """A time limit in whole seconds (``minTimeLimit``..``maxTimeLimit``), or None when absent."""
    if value is None:
        return None
    lo, hi = LIMITS["minTimeLimit"], LIMITS["maxTimeLimit"]
    # 30.0 is a whole number in JSON terms (JavaScript reads it as 30), so accept it the same way.
    whole = isinstance(value, (int, float)) and not isinstance(value, bool) and float(value).is_integer()
    if not whole or not lo <= value <= hi:  # type: ignore[operator]
        add(path, f"must be a whole number of seconds from {lo} to {hi}")
        return None
    return int(value)  # type: ignore[arg-type]


def _check_math(raw: dict, path: str, add: Adder, is_math: bool) -> tuple[str, float]:
    """The ``form`` and ``tolerance`` of a ``math`` answer."""
    form, tolerance = raw.get("form"), raw.get("tolerance")
    if not is_math:
        for key in ("form", "tolerance"):
            if raw.get(key) is not None:
                add(f"{path}.{key}", 'is only used with match "math"')
        return "any", 0
    for key in ("caseSensitive", "language", "multiline"):
        if raw.get(key) is not None:
            add(f"{path}.{key}", 'is not used with match "math"')
    if form is not None and form not in FORMS:
        add(f"{path}.form", f"must be one of {', '.join(FORMS)}")
        form = None
    if tolerance is not None and (isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not 0 < tolerance <= 1e6):
        add(f"{path}.tolerance", "must be a number above 0 and at most 1000000")
        tolerance = None
    return form or "any", tolerance or 0


def _math_text(value: str, path: str, add: Adder) -> str:
    """Text people read, which may have formulas between ``$``` and ``` `$ ``."""
    problem = math_problem(value) if "$`" in value else None
    if problem:
        add(path, problem)
    return value


def _check_command(raw: dict, path: str, add: Adder) -> dict[str, Any]:
    """Validate the fields of a typed-answer question. Returns them normalised, in canonical order."""
    out: dict[str, Any] = {}
    shell = raw.get("shell")
    if shell is not None:
        if not isinstance(shell, str):
            add(f"{path}.shell", "must be a string")
        elif js_length(shell) > LIMITS["maxShell"]:
            add(f"{path}.shell", f"must be at most {LIMITS['maxShell']} characters")
        elif shell.strip():
            out["shell"] = shell.strip()

    mode = raw.get("match", DEFAULT_MODE)
    if mode not in QUESTION_MODES:
        add(f"{path}.match", f"must be one of {', '.join(QUESTION_MODES)}")
        mode = DEFAULT_MODE
    is_math = mode == MATH_MODE
    form, tolerance = _check_math(raw, path, add, is_math)

    accept: list[str] = []
    raw_accept = raw.get("accept")
    if not isinstance(raw_accept, list) or not raw_accept:
        add(f"{path}.accept", "must be a non-empty array of accepted answers")
    else:
        if len(raw_accept) > LIMITS["maxAccept"]:
            add(f"{path}.accept", f"at most {LIMITS['maxAccept']} accepted answers")
        for i, a in enumerate(raw_accept[: LIMITS["maxAccept"]]):
            ap = f"{path}.accept[{i}]"
            text = _text(a, ap, LIMITS["maxAcceptText"], add, True)
            if not text:
                continue
            if text in accept:
                add(ap, "duplicate accepted answer")
                continue
            if mode == "regex":
                problem = regex_problem(text)
                if problem:
                    add(ap, problem)
            if is_math:
                problem = answer_problem(text, form)
                if problem:
                    add(ap, problem)
            accept.append(text)
    out["accept"] = accept

    if mode != DEFAULT_MODE:
        out["match"] = mode
    if form != "any":
        out["form"] = form
    if tolerance:
        out["tolerance"] = tolerance
    cs = raw.get("caseSensitive")
    if cs is not None:
        if not isinstance(cs, bool):
            add(f"{path}.caseSensitive", "must be true or false")
        elif cs != CASE_SENSITIVE_DEFAULT[mode]:
            out["caseSensitive"] = cs
    lang = raw.get("language")
    if lang is not None:
        if lang not in LANGUAGES:
            add(f"{path}.language", f"must be one of {', '.join(LANGUAGES)}")
        else:
            out["language"] = lang
    multiline = raw.get("multiline")
    if multiline is not None:
        if not isinstance(multiline, bool):
            add(f"{path}.multiline", "must be true or false")
        elif multiline:
            out["multiline"] = True
    example = _text(raw.get("example"), f"{path}.example", LIMITS["maxAcceptText"], add, False)
    if example:
        out["example"] = example
        usable = accept and (mode != "regex" or not any(regex_problem(a) for a in accept))
        if is_math:
            if usable and not is_math_match(example, accept, form, tolerance):
                add(f"{path}.example", "is not one of the accepted answers")
        elif usable and not is_match(example, accept, mode, out.get("caseSensitive"), multiline=bool(out.get("multiline")),
                                   language=out.get("language", "")):
            add(f"{path}.example", "is not one of the accepted answers")
    return out


def validate_question(raw: object, path: str = "question") -> dict[str, Any]:
    """Like :func:`check_question` but raises :class:`QuestionValidationError`."""
    question, issues = check_question(raw, path)
    if issues:
        raise QuestionValidationError(f"Question is invalid ({len(issues)} problem(s)).", issues)
    assert question is not None
    return question


def _check_graph(raw: object, path: str, add: Adder) -> str:
    text = _text(raw, path, LIMITS["maxGraph"], add, False, keep_whitespace=True)
    problem = graph_problem(text) if text else None
    if problem:
        add(path, problem)
    return text


def _check_image(raw: object, path: str, add: Adder) -> dict[str, str] | None:
    if not _is_obj(raw):
        add(path, "must be an object")
        return None
    assert isinstance(raw, dict)
    _unknown_keys(raw, IMAGE_KEYS, path, add)
    file = raw.get("file")
    if not isinstance(file, str) or len(file) > LIMITS["maxImageName"] or not IMAGE_FILE.match(file):
        add(f"{path}.file", 'must be the name of a picture in decks/images, such as "stp-triangle.svg"')
    alt = _text(raw.get("alt"), f"{path}.alt", LIMITS["maxAlt"], add, True)
    return {"file": str(file), "alt": alt}


def _whole(value: object, path: str, most: int, add: Adder) -> int:
    if (not isinstance(value, (int, float)) or isinstance(value, bool)  # 90.0 is 90, as in JavaScript
            or not float(value).is_integer() or not 1 <= value <= most):
        add(path, f"must be a whole number from 1 to {most}")
        return 0
    return int(value)


def _check_exam(raw: object, categories: set[str] | None, add: Adder) -> dict[str, Any] | None:
    """The real exam a deck prepares for. ``categories`` is None when the questions themselves have problems."""
    if not _is_obj(raw):
        add("exam", "must be an object")
        return None
    assert isinstance(raw, dict)
    _unknown_keys(raw, EXAM_KEYS, "exam", add)
    exam: dict[str, Any] = {"questions": _whole(raw.get("questions"), "exam.questions", LIMITS["maxQuestions"], add)}
    if "minutes" in raw:
        exam["minutes"] = _whole(raw["minutes"], "exam.minutes", LIMITS["maxExamMinutes"], add)
    domains: list[dict[str, Any]] = []
    raw_domains = raw.get("domains")
    if not isinstance(raw_domains, list) or not 2 <= len(raw_domains) <= LIMITS["maxDomains"]:
        add("exam.domains", f"must be an array of 2-{LIMITS['maxDomains']} domains")
    else:
        for i, d in enumerate(raw_domains):
            p = f"exam.domains[{i}]"
            if not _is_obj(d):
                add(p, "must be an object")
                continue
            _unknown_keys(d, DOMAIN_KEYS, p, add)
            category = _text(d.get("category"), f"{p}.category", LIMITS["maxCategory"], add, True)
            weight = _whole(d.get("weight"), f"{p}.weight", 100, add)
            if category and any(x["category"] == category for x in domains):
                add(f"{p}.category", f'duplicate category "{category}"')
            elif category and categories is not None and category not in categories:
                add(f"{p}.category", f'no question has the category "{category}"')
            domains.append({"category": category, "weight": weight})
    exam["domains"] = domains
    return exam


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

    exam = None
    if "exam" in raw:
        whole = isinstance(raw_questions, list) and len(questions) == len(raw_questions)
        exam = _check_exam(raw["exam"], {q.get("category", "") for q in questions} if whole else None, add)

    if issues:
        return None, issues
    deck: dict[str, Any] = {"schema": DECK_SCHEMA, "id": deck_id, "title": title}
    if description:
        deck["description"] = description
    if tags:
        deck["tags"] = tags
    if exam:
        deck["exam"] = exam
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
