"""Exam topics (``exams/<exam tag>.json``): which questions and labs cover which topic of an exam.

Decks and labs are named for their subject and may serve several exams, so they don't say which
exam topic they cover. One file per exam does, in the format ``sparkquill.exam/1``::

    {"schema": "sparkquill.exam/1", "id": "ccna", "version": "200-301 v2.0",
     "source": "https://...", "checked": "2026-12-24",
     "domains": [{"id": "1", "title": "...", "weight": 25,
                  "topics": [{"id": "1.1", "title": "...", "questions": {"<deck id>": ["q1"]},
                              "labs": ["<lab id>"], "guides": ["networking-reference/subnetting"]}]}]}

``id`` is an exam tag of :mod:`sparkquill.tags`. The weights add up to 100, give or take one for
rounding. A domain without a ``weight`` is background: worth knowing, but not in this version of the
exam. When no domain has one, because the exam publishes none, every domain counts. ``mock`` is optional
and turns on a mock exam over every deck. ``guides`` names reference pages of the Academy that teach the topic. :func:`check_exams` makes sure that each question and lab
tagged with the exam has a topic, so nothing is left out of the progress page.

The website works out how far you are in each topic (``web/assets/js/core/exams.js``), and
:func:`sparkquill.gamify.record_topics` keeps the levels you reached.
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping

from .errors import DeckLoadError, ErrorCode, ExamTopicsError
from .models import Deck, Exam
from .tags import EXAMS

FORMAT = "sparkquill.exam/1"
CATALOG_FORMAT = "sparkquill.exams/1"
#: What comes before the exam in the id of a deck made from exam topics.
TOPIC_PREFIX = "topic:"
EXAM_PREFIX = "exam:"
MAX_TITLE = 80
TOPIC_ID = re.compile(r"[a-z0-9](?:[a-z0-9.-]{0,22}[a-z0-9])?")
_KEYS = {"schema", "id", "version", "source", "checked", "mock", "domains"}
_MOCK_KEYS = {"questions", "minutes", "note"}
_DOMAIN_KEYS = {"id", "title", "weight", "topics"}
_TOPIC_KEYS = {"id", "title", "questions", "labs", "guides"}


def _is_count(value: Any, most: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= most


def _is_day(value: Any) -> bool:
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def validate_exam(data: Any) -> list[dict[str, str]]:
    """The problems in one exam file (empty when it is fine). Decks and labs are :func:`check_exams`'s job."""
    issues: list[dict[str, str]] = []

    def bad(where: str, message: str) -> None:
        issues.append({"path": where, "message": message})

    def keys(obj: dict[str, Any], allowed: set[str], where: str) -> None:
        for key in sorted(set(obj) - allowed):
            bad(f"{where}{key}", "is not allowed")

    def text(obj: dict[str, Any], key: str, where: str, most: int = MAX_TITLE) -> None:
        value = obj.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > most:
            bad(f"{where}{key}", f"must be text of 1 to {most} characters")

    if not isinstance(data, dict):
        return [{"path": "$", "message": "must be an object"}]
    keys(data, _KEYS, "")
    if data.get("schema") != FORMAT:
        bad("schema", f'must be "{FORMAT}"')
    if data.get("id") not in EXAMS:
        bad("id", "must be an exam tag of sparkquill.tags")
    text(data, "version", "")
    if not isinstance(data.get("source"), str) or not data["source"].startswith("https://"):
        bad("source", "must be the https address of the topic list")
    if not _is_day(data.get("checked")):
        bad("checked", "must be the day the list was checked, as YYYY-MM-DD")
    if "mock" in data:
        mock = data["mock"]
        if not isinstance(mock, dict):
            bad("mock", "must be an object")
        else:
            keys(mock, _MOCK_KEYS, "mock.")
            if not _is_count(mock.get("questions"), 1000):
                bad("mock.questions", "must be a whole number from 1 to 1000")
            if not _is_count(mock.get("minutes"), 600):
                bad("mock.minutes", "must be a whole number from 1 to 600")
            if "note" in mock:
                text(mock, "note", "mock.", 300)
    domains = data.get("domains")
    if not isinstance(domains, list) or not domains:
        bad("domains", "must be a non-empty list")
        return issues
    ids: set[str] = set()
    titles: set[str] = set()
    placed: dict[tuple[str, str], str] = {}
    total = 0
    for i, domain in enumerate(domains):
        at = f"domains[{i}]"
        if not isinstance(domain, dict):
            bad(at, "must be an object")
            continue
        keys(domain, _DOMAIN_KEYS, f"{at}.")
        text(domain, "title", f"{at}.")
        if domain.get("title") in titles:
            bad(f"{at}.title", "is used twice")
        titles.add(str(domain.get("title")))
        if not isinstance(domain.get("id"), str) or not TOPIC_ID.fullmatch(domain["id"]):
            bad(f"{at}.id", "must be lower-case letters, digits, dots and dashes, up to 24")
        if "weight" in domain:
            if _is_count(domain["weight"], 100):
                total += domain["weight"]
            else:
                bad(f"{at}.weight", "must be a whole number from 1 to 100")
        topics = domain.get("topics")
        if not isinstance(topics, list) or not topics:
            bad(f"{at}.topics", "must be a non-empty list")
            continue
        for n, topic in enumerate(topics):
            where = f"{at}.topics[{n}]"
            if not isinstance(topic, dict):
                bad(where, "must be an object")
                continue
            keys(topic, _TOPIC_KEYS, f"{where}.")
            text(topic, "title", f"{where}.")
            topic_id = topic.get("id")
            if not isinstance(topic_id, str) or not TOPIC_ID.fullmatch(topic_id):
                bad(f"{where}.id", "must be lower-case letters, digits, dots and dashes, up to 24")
            elif topic_id in ids:
                bad(f"{where}.id", f'duplicate id "{topic_id}"')
            else:
                ids.add(topic_id)
            labs = topic.get("labs", [])
            if not isinstance(labs, list) or not all(isinstance(x, str) and x for x in labs) or len(set(labs)) != len(labs):
                bad(f"{where}.labs", "must be a list of lab ids without repeats")
            guides = topic.get("guides", [])
            if not isinstance(guides, list) or not all(isinstance(x, str) and x for x in guides) or len(set(guides)) != len(guides):
                bad(f"{where}.guides", "must be a list of reference pages (<shelf>/<page>) without repeats")
            questions = topic.get("questions")
            if not isinstance(questions, dict) or not questions:
                bad(f"{where}.questions", "must name at least one deck with questions")
                continue
            for deck_id, listed in questions.items():
                if not isinstance(listed, list) or not listed or not all(isinstance(q, str) and q for q in listed):
                    bad(f"{where}.questions.{deck_id}", "must be a non-empty list of question ids")
                    continue
                for q in listed:
                    if (deck_id, q) in placed:
                        bad(f"{where}.questions.{deck_id}", f'"{q}" is already in {placed[deck_id, q]}')
                    placed[deck_id, q] = where
    if total and not 99 <= total <= 101:  # some exam bodies print rounded weights
        bad("domains", f"the weights add up to {total}, not 100")
    if "mock" in data and not total:
        bad("mock", "needs domains with a weight")
    return issues


def load_exam(path: str | Path) -> dict[str, Any]:
    """Read and check one exam file. Raises :class:`ExamTopicsError` listing every problem."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise ExamTopicsError(f"Could not read {path.name}.", [{"path": path.name, "message": str(err)}]) from err
    issues = validate_exam(data)
    if not issues and path.name != f"{data['id']}.json":
        issues = [{"path": "id", "message": f'the file must be called "{data["id"]}.json"'}]
    if issues:
        raise ExamTopicsError(f"{path.name} is not a valid exam file.", issues)
    return data


def exam_topics(exam: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Every topic of an exam in order."""
    return [topic for domain in exam["domains"] for topic in domain["topics"]]


def exam_domains(exam: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The domains the exam asks about: the ones with a weight, or all of them when none has one."""
    return [d for d in exam["domains"] if "weight" in d] or list(exam["domains"])


def check_exams(folder: str | Path, decks: Iterable[Deck], labs: Iterable[Mapping[str, Any]],
                guides: Mapping[str, Iterable[str]] | None = None) -> tuple[list[str], list[dict[str, Any]]]:
    """``(problems, exams)`` for the ``exams/`` folder: every name must exist, and everything tagged with an exam needs a topic.

    ``guides`` maps each reference page (``<shelf>/<page>``) to the decks it names. Without it, the study guides of a topic aren't checked.
    """
    folder = Path(folder)
    problems: list[str] = []
    exams: list[dict[str, Any]] = []
    questions = {d.id: {q.id for q in d.questions} for d in decks}
    deck_tags = {d.id: d.tags for d in decks}
    lab_tags = {lab["id"]: lab.get("tags", []) for lab in labs}
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        where = f"exams/{path.name}"
        if path.name == "README.md":
            continue
        if path.suffix != ".json":
            problems.append(f"{where}: only <exam tag>.json files belong here")
            continue
        try:
            exam = load_exam(path)
        except ExamTopicsError as err:
            problems += [f"{where}: {i['path']}: {i['message']}" for i in err.issues]
            continue
        exams.append(exam)
        placed: dict[str, set[str]] = {}
        used_labs: set[str] = set()
        for topic in exam_topics(exam):
            for deck_id, ids in topic["questions"].items():
                placed.setdefault(deck_id, set()).update(ids)
                missing = [q for q in ids if q not in questions.get(deck_id, set())]
                if missing:
                    problems.append(f"{where}: topic {topic['id']} names questions that don't exist: {deck_id} {', '.join(missing[:8])}")
            for lab in topic.get("labs", []):
                used_labs.add(lab)
                if lab not in lab_tags:
                    problems.append(f'{where}: topic {topic["id"]} names a lab that doesn\'t exist: "{lab}"')
            for guide in topic.get("guides", []) if guides is not None else []:
                if guide not in guides:
                    problems.append(f'{where}: topic {topic["id"]} names a study guide that doesn\'t exist: "{guide}"')
                elif not set(guides[guide]) & set(topic["questions"]):  # the website finds its title through the deck
                    problems.append(f'{where}: topic {topic["id"]} names "{guide}", which has none of the topic\'s decks in its "decks:"')
        for deck_id, tags in deck_tags.items():
            left = questions[deck_id] - placed.get(deck_id, set())
            if exam["id"] in tags and left:
                problems.append(f"{where}: {deck_id} has questions without a topic: {', '.join(sorted(left)[:8])}")
        problems += [f'{where}: lab "{lab}" has no topic' for lab, tags in lab_tags.items() if exam["id"] in tags and lab not in used_labs]
    return problems, exams


def load_exams_dir(folder: str | Path) -> list[dict[str, Any]]:
    """Every exam in a folder, by file name."""
    return [load_exam(path) for path in sorted(Path(folder).glob("*.json"))]


def build_exam_catalog(exams: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """``exams/index.json`` of the website: each exam with the decks and labs it uses."""
    entries = []
    for exam in exams:
        topics = exam_topics(exam)
        short, full = EXAMS[exam["id"]]
        entries.append({"id": exam["id"], "file": f"{exam['id']}.json", "name": short, "title": full, "topics": len(topics),
                        "decks": list(dict.fromkeys(d for t in topics for d in t["questions"])),
                        "labs": list(dict.fromkeys(lab for t in topics for lab in t.get("labs", [])))})
    return {"schema": CATALOG_FORMAT, "exams": entries}


def _collect(topics: Iterable[Mapping[str, Any]], decks: Mapping[str, Deck], category: str | None = None) -> list[Any]:
    out = []
    for topic in topics:
        for deck_id, ids in topic["questions"].items():
            if deck_id not in decks:
                raise DeckLoadError(f'The deck "{deck_id}" is missing.', code=ErrorCode.DECK_NOT_FOUND)
            for question_id in ids:
                q = decks[deck_id].question(question_id)
                out.append(replace(q, id=f"{deck_id}/{question_id}", category=q.category if category is None else category))
    return out


def topic_deck(exam: Mapping[str, Any], topic_id: str, decks: Mapping[str, Deck]) -> Deck:
    """The questions of one topic as a deck. Question ids become ``<deck>/<question>``."""
    for topic in exam_topics(exam):
        if topic["id"] == topic_id:
            return Deck(id=f"{TOPIC_PREFIX}{exam['id']}/{topic_id}", title=topic["title"], questions=tuple(_collect([topic], decks)),
                        tags=(exam["id"],))
    raise DeckLoadError(f'The exam "{exam["id"]}" has no topic "{topic_id}".', code=ErrorCode.DECK_NOT_FOUND,
                        hint=f"List them with: sparkquill exams {exam['id']}")


def exam_deck(exam: Mapping[str, Any], decks: Mapping[str, Deck]) -> Deck:
    """Every question of the exam as one deck, with the domain as category. ``mock`` in the file gives it a mock exam."""
    weighted = exam_domains(exam)
    questions = [q for d in weighted for q in _collect(d["topics"], decks, d["title"])]
    mock = exam.get("mock")
    real = Exam(mock["questions"], tuple((d["title"], d["weight"]) for d in weighted), mock["minutes"]) if mock else None
    return Deck(id=f"{EXAM_PREFIX}{exam['id']}", title=f"{EXAMS[exam['id']][0]}: every topic", questions=tuple(questions),
                description=(mock or {}).get("note", ""), tags=(exam["id"],), exam=real)


__all__ = ["CATALOG_FORMAT", "EXAM_PREFIX", "FORMAT", "TOPIC_PREFIX", "build_exam_catalog", "check_exams", "exam_deck", "exam_domains",
           "exam_topics", "load_exam", "load_exams_dir", "topic_deck", "validate_exam"]
