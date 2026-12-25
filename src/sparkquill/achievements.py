"""Achievements (``achievements/<set>.json``): what you earn for finishing tracks, labs, quizzes and exams.

One file per subject, so each Academy track brings its own (named after the track), in the format
``sparkquill.achievements/1``::

    {"schema": "sparkquill.achievements/1", "id": "kql-hunting", "title": "KQL threat hunting",
     "mark": "KQL", "group": "academy", "order": 70,
     "achievements": [{"id": "spray-spotter", "name": "Spray spotter", "tier": "foothold",
                       "about": "You found one password tried on every account.",
                       "needs": {"lessons": ["kql-hunting/k01-password-spray-and-brute-force"]}}]}

``needs`` says what it takes, and everything in it must hold (``achievements/README.md`` lists the
kinds). Nobody writes down how to earn one: :func:`check_achievements` turns ``needs`` into *checks*
with a text and a link, and the build saves them in ``achievements/index.json``. The website works out
which ones you have reached (``web/assets/js/core/achievements.js``), and
:func:`sparkquill.gamify.record_achievements` keeps them.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

from .errors import AchievementsError
from .gamify import TOPIC_LEVELS, normalise_profile

FORMAT = "sparkquill.achievements/1"
INDEX_FORMAT = "sparkquill.achievement-index/1"
#: Tier -> (name, XP), from easy to rare.
TIERS: dict[str, tuple[str, int]] = {
    "foothold": ("Foothold", 15), "escalation": ("Escalation", 40), "root": ("Root", 100), "zero-day": ("Zero-day", 200),
}
#: Group -> its heading, in the order of the page.
GROUPS: dict[str, str] = {"site": "All over the site", "academy": "Academy tracks", "labs": "Terminal Labs", "exams": "Exams"}
#: Things that count once and leave nothing else behind: id -> (what to do, page). The page calls ``recordAction(store, id)``.
ACTIONS: dict[str, tuple[str, str]] = {
    "theme-changed": ("Choose another color theme (press T on any page)", "about.html#themes"),
    "offline-saved": ("Save the site for offline use", "offline.html#offline"),
    "deck-shared": ("Copy a link to one of your decks or labs", "quizzes.html#custom-title"),
    "deck-received": ("Save a deck or lab that someone shared with you", "shared.html"),
    "shortcuts-opened": ("Open the list of keyboard shortcuts (press ? on any page)", "about.html#themes"),
}
#: What ``totals`` can count, with its text for a number.
TOTALS: dict[str, tuple[str, str]] = {
    "labs": ("Clear {} different labs", "terminal.html"), "lessons": ("Finish {} Academy lessons", "academy.html"),
    "quizzes": ("Finish {} quizzes", "quizzes.html"), "streak": ("Study {} days in a row", "stats.html"),
}
#: A quiz score counts for a run of this many questions, or the whole deck when it is shorter.
QUIZ_RUN = 20
MAX_NAME = 40
MAX_ABOUT = 160
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
_KEYS = {"schema", "id", "title", "mark", "group", "order", "achievements"}
_ENTRY_KEYS = {"id", "name", "tier", "about", "needs"}
_LISTS = ("lessons", "labs", "sql", "data", "speedruns", "actions")
_NEEDS = (*_LISTS, "track", "quizzes", "topics", "exam", "totals")
_EXAM_KEYS = {"id", "level", "domain"}


@dataclass
class Subjects:
    """Everything an achievement can name, by id."""

    lessons: dict[str, tuple[str, str]] = field(default_factory=dict)     # key -> (title, page)
    tracks: dict[str, tuple[str, list[str]]] = field(default_factory=dict)  # id -> (title, written lessons)
    labs: dict[str, str] = field(default_factory=dict)                    # id -> title
    decks: dict[str, tuple[str, int]] = field(default_factory=dict)       # id -> (title, questions)
    exams: dict[str, Mapping[str, Any]] = field(default_factory=dict)     # id -> the exam file, with its name
    sql: dict[str, str] = field(default_factory=dict)                     # exercise -> title
    data: dict[str, tuple[str, list[str]]] = field(default_factory=dict)  # practice file -> (title, question ids)
    speedruns: dict[str, tuple[str, int]] = field(default_factory=dict)   # ladder -> (title, commands)


def _is_whole(value: Any, least: int, most: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and least <= value <= most


def validate_set(data: Any) -> list[dict[str, str]]:
    """The problems in one achievement file (empty when it is fine). Whether the names exist is :func:`check_achievements`'s job."""
    issues: list[dict[str, str]] = []

    def bad(where: str, message: str) -> None:
        issues.append({"path": where, "message": message})

    def text(obj: Mapping[str, Any], key: str, where: str, most: int) -> None:
        value = obj.get(key)
        if not isinstance(value, str) or value != value.strip() or not 1 <= len(value) <= most:
            bad(f"{where}{key}", f"must be text of 1 to {most} characters")

    def keys(obj: Mapping[str, Any], allowed: Iterable[str], where: str) -> None:
        for key in sorted(set(obj) - set(allowed)):
            bad(f"{where}{key}", "is not allowed")

    if not isinstance(data, dict):
        return [{"path": "$", "message": "must be an object"}]
    keys(data, _KEYS, "")
    if data.get("schema") != FORMAT:
        bad("schema", f'must be "{FORMAT}"')
    if not isinstance(data.get("id"), str) or not SLUG.fullmatch(data["id"]):
        bad("id", "must be lower-case letters, digits and dashes, up to 40")
    text(data, "title", "", MAX_NAME * 2)
    text(data, "mark", "", 4)
    if data.get("group") not in GROUPS:
        bad("group", f"must be one of: {', '.join(GROUPS)}")
    if not _is_whole(data.get("order"), 0, 9999):
        bad("order", "must be a whole number from 0 to 9999")
    entries = data.get("achievements")
    if not isinstance(entries, list) or not entries:
        bad("achievements", "must be a non-empty list")
        return issues
    seen: set[str] = set()
    for i, entry in enumerate(entries):
        at = f"achievements[{i}]"
        if not isinstance(entry, dict):
            bad(at, "must be an object")
            continue
        keys(entry, _ENTRY_KEYS, f"{at}.")
        name = entry.get("id")
        if not isinstance(name, str) or not SLUG.fullmatch(name):
            bad(f"{at}.id", "must be lower-case letters, digits and dashes, up to 40")
        elif name in seen:
            bad(f"{at}.id", f'duplicate id "{name}"')
        elif len(f"{data.get('id')}/{name}") > 64:
            bad(f"{at}.id", "is too long together with the id of the set (64 characters)")
        seen.add(str(name))
        text(entry, "name", f"{at}.", MAX_NAME)
        text(entry, "about", f"{at}.", MAX_ABOUT)
        if entry.get("tier") not in TIERS:
            bad(f"{at}.tier", f"must be one of: {', '.join(TIERS)}")
        needs = entry.get("needs")
        if not isinstance(needs, dict) or not needs:
            bad(f"{at}.needs", "must say what it takes")
            continue
        where = f"{at}.needs."
        keys(needs, _NEEDS, where)
        for key in _LISTS:
            value = needs.get(key, ["x"])
            if not isinstance(value, list) or not value or not all(isinstance(x, str) and x for x in value) or len(set(value)) != len(value):
                bad(f"{where}{key}", "must be a non-empty list of ids without repeats")
        if "track" in needs and not isinstance(needs["track"], str):
            bad(f"{where}track", "must be the id of a track")
        for key, least, most in (("quizzes", 1, 100), ("topics", 1, len(TOPIC_LEVELS)), ("totals", 1, 9999)):
            value = needs.get(key, {"x": 1})
            if not isinstance(value, dict) or not value or not all(_is_whole(n, least, most) for n in value.values()):
                bad(f"{where}{key}", f"must map ids to whole numbers from {least} to {most}")
        for key in sorted(set(needs["totals"]) - set(TOTALS)) if isinstance(needs.get("totals"), dict) else []:
            bad(f"{where}totals.{key}", f"must be one of: {', '.join(TOTALS)}")
        if "exam" in needs:
            exam = needs["exam"]
            if not isinstance(exam, dict) or not isinstance(exam.get("id"), str) or not _is_whole(exam.get("level"), 1, len(TOPIC_LEVELS)) \
                    or set(exam) - _EXAM_KEYS or not isinstance(exam.get("domain", ""), str):
                bad(f"{where}exam", f"must be an object with the id of an exam, a level from 1 to {len(TOPIC_LEVELS)} and maybe a domain")
    return issues


def load_set(path: str | Path) -> dict[str, Any]:
    """Read and check one achievement file. Raises :class:`AchievementsError` listing every problem."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise AchievementsError(f"Could not read {path.name}.", [{"path": path.name, "message": str(err)}]) from err
    issues = validate_set(data)
    if not issues and path.name != f"{data['id']}.json":
        issues = [{"path": "id", "message": f'the file must be called "{data["id"]}.json"'}]
    if issues:
        raise AchievementsError(f"{path.name} is not a valid achievement file.", issues)
    return data


def load_achievements_dir(folder: str | Path) -> list[dict[str, Any]]:
    """Every set in a folder, in the order of the page."""
    sets = [load_set(path) for path in Path(folder).glob("*.json")]
    return sorted(sets, key=lambda s: (list(GROUPS).index(s["group"]), s["order"], s["id"]))


def _checks(needs: Mapping[str, Any], subjects: Subjects) -> list[dict[str, Any]]:
    """What ``needs`` asks for, as checks: ``type``, the ``keys`` to look up, maybe a ``value``, and a text and link for the page.

    Raises :class:`AchievementsError` for the first name that doesn't exist.
    """
    out: list[dict[str, Any]] = []

    def find(table: Mapping[str, Any], key: str, what: str) -> Any:
        if key not in table:
            raise AchievementsError(f'names {what} that doesn\'t exist: "{key}"')
        return table[key]

    def add(kind: str, names: list[str], text: str, url: str, value: int | None = None, **more: Any) -> None:
        out.append({"type": kind, "keys": names, **({} if value is None else {"value": value}), **more, "text": text, "url": url})

    if "track" in needs:
        title, lessons = find(subjects.tracks, needs["track"], "a track")
        add("lesson", list(lessons), f"Finish every lesson of {title}", f"academy/{needs['track']}/index.html")
    for key in needs.get("lessons", []):
        title, page = find(subjects.lessons, key, "a lesson")
        add("lesson", [key], title, page)
    for key in needs.get("labs", []):
        add("lab", [key], f"Lab: {find(subjects.labs, key, 'a lab')}", f"terminal.html?lab={key}")
    for key, percent in needs.get("quizzes", {}).items():
        title, size = find(subjects.decks, key, "a deck")
        run = min(QUIZ_RUN, size)
        add("quiz", [key], f"Score {percent}% on {run} or more questions of {title}", f"play.html?deck={key}", percent, least=run)
    for key, level in needs.get("topics", {}).items():
        exam_id, _, topic_id = key.partition("/")
        exam = find(subjects.exams, exam_id, "an exam")
        titles = {t["id"]: t["title"] for d in exam["domains"] for t in d["topics"]}
        title = find(titles, topic_id, f"a topic of {exam_id}")
        add("topic", [key], f"{TOPIC_LEVELS[level - 1][0]}: {title}", f"progress.html?exam={exam_id}#topic-{topic_id}", level)
    if "exam" in needs:
        exam_id, level = needs["exam"]["id"], needs["exam"]["level"]
        exam = find(subjects.exams, exam_id, "an exam")
        domains = {d["id"]: d for d in exam["domains"]}
        if "domain" in needs["exam"]:
            chosen = [find(domains, needs["exam"]["domain"], f"a domain of {exam_id}")]
            what = f"every topic of {chosen[0]['title']}"
        else:
            chosen = [d for d in exam["domains"] if "weight" in d] or list(exam["domains"])
            what = f"every {exam['name']} topic"
        verb = ("Cover", "Understand", "Master")[level - 1]
        add("topic", [f"{exam_id}/{t['id']}" for d in chosen for t in d["topics"]], f"{verb} {what}", f"progress.html?exam={exam_id}", level)
    for key in needs.get("sql", []):
        add("sql", [key], f"SQL exercise: {find(subjects.sql, key, 'a SQL exercise')}", f"sql.html#{key}")
    for key in needs.get("data", []):
        title, questions = find(subjects.data, key, "a practice file")
        add("data", [f"{key}/{q}" for q in questions], f"Answer every question about {title}", f"data.html#{key}")
    for key in needs.get("speedruns", []):
        title, size = find(subjects.speedruns, key, "a speed-run ladder")
        add("speedrun", [key], f"Climb the whole ladder: {title}", f"speedrun.html?ladder={key}", size)
    for key in needs.get("actions", []):
        text, url = find(ACTIONS, key, "an action")
        add("action", [key], text, url)
    for key, number in needs.get("totals", {}).items():
        text, url = TOTALS[key]
        add("total", [key], text.format(number), url, number)
    return out


def check_achievements(folder: str | Path, subjects: Subjects) -> tuple[list[str], dict[str, Any]]:
    """``(problems, index)`` for the ``achievements/`` folder. The index is what the website reads (``achievements/index.json``)."""
    folder = Path(folder)
    problems: list[str] = []
    sets: list[dict[str, Any]] = []
    names: dict[str, str] = {}
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        where = f"achievements/{path.name}"
        if path.name == "README.md":
            continue
        if path.suffix != ".json":
            problems.append(f"{where}: only <set>.json files belong here")
            continue
        try:
            data = load_set(path)
        except AchievementsError as err:
            problems += [f"{where}: {i['path']}: {i['message']}" for i in err.issues]
            continue
        entries = []
        for entry in data["achievements"]:
            if entry["name"].lower() in names:
                problems.append(f'{where}: "{entry["name"]}" is also the name of {names[entry["name"].lower()]}')
            names[entry["name"].lower()] = f"{data['id']}/{entry['id']}"
            try:
                checks = _checks(entry["needs"], subjects)
            except AchievementsError as err:
                problems.append(f"{where}: {entry['id']} {err.message}")
                continue
            entries.append({"id": entry["id"], "name": entry["name"], "tier": entry["tier"], "xp": TIERS[entry["tier"]][1],
                            "about": entry["about"], "checks": checks})
        sets.append({"id": data["id"], "title": data["title"], "mark": data["mark"], "group": data["group"], "order": data["order"],
                     "achievements": entries})
    sets.sort(key=lambda s: (list(GROUPS).index(s["group"]), s["order"], s["id"]))
    return problems, {"schema": INDEX_FORMAT, "groups": [{"id": k, "title": v} for k, v in GROUPS.items()],
                      "tiers": [{"id": k, "name": name, "xp": xp} for k, (name, xp) in TIERS.items()], "sets": sets}


def reached_in_terminal(sets: Iterable[Mapping[str, Any]], profile: Any) -> dict[str, int]:
    """The achievements a terminal profile has reached and not unlocked yet, as ``{"<set>/<id>": XP}``.

    The terminal knows your labs, lessons, topics and totals. An achievement that needs anything
    else (a quiz score, a whole track or exam, the SQL console ...) is left to the website.
    """
    p = normalise_profile(profile)
    totals = {"labs": len(p["cleared"]), "lessons": len(p["lessons"]), "quizzes": p["quizzes"], "streak": p["streak"]["best"]}
    out = {}
    for group in sets:
        for entry in group["achievements"]:
            needs, key = entry["needs"], f"{group['id']}/{entry['id']}"
            if key in p["achievements"] or set(needs) - {"labs", "lessons", "topics", "totals", "actions"}:
                continue
            if (set(needs.get("labs", [])) <= set(p["cleared"]) and set(needs.get("lessons", [])) <= set(p["lessons"])
                    and set(needs.get("actions", [])) <= set(p["actions"])
                    and all(p["topics"].get(k, 0) >= n for k, n in needs.get("topics", {}).items())
                    and all(totals[k] >= n for k, n in needs.get("totals", {}).items())):
                out[key] = TIERS[entry["tier"]][1]
    return out


__all__ = ["ACTIONS", "FORMAT", "GROUPS", "INDEX_FORMAT", "Subjects", "TIERS", "check_achievements", "load_achievements_dir", "load_set",
           "reached_in_terminal", "validate_set"]
