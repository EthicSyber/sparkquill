"""XP, ranks, badges and streaks: the game layer on top of quizzes and Terminal Labs.

A *profile* is a small JSON object. The website keeps it in browser storage and
the ``sparkquill`` command keeps it in ``~/.sparkquill/profile.json`` (or
``$SPARKQUILL_HOME/profile.json``). ``web/assets/js/core/gamify.js`` is the
mirror of this module, and ``tests/fixtures/gamify.json`` (written by
``scripts/make_fixtures.py``) keeps the two scoring the same way.

How XP is earned:

* **Labs:** each completed objective is worth 10, 15, 20 or 25 XP (entry to
  expert). Clearing the lab adds half that again, plus bonuses for using no
  hints, typing no wrong commands, and finishing a timed lab in under half its
  time. Replaying a lab you have already cleared earns 25%.
* **Quizzes:** 2 XP per correct answer, plus 10 for a perfect score on 5 or
  more questions.
* **Academy lessons:** 10 XP the first time a lesson is marked done.
* **Exam topics:** 25 XP for covering a topic, 50 more for understanding it and
  100 more for mastering it (see :data:`TOPIC_LEVELS`).

Everything here is pure: functions take a profile and return a new one.
"""
from __future__ import annotations

import copy
import re
from datetime import date
from typing import TYPE_CHECKING, Any

from .errors import InvalidArgumentError

if TYPE_CHECKING:  # pragma: no cover
    from pathlib import Path

PROFILE_VERSION = 1
BACKUP_SCHEMA = "sparkquill.backup/1"

#: XP needed for each rank, lowest first.
RANKS: tuple[tuple[int, str], ...] = (
    (0, "Newbie"),
    (100, "Script runner"),
    (300, "Operator"),
    (700, "Specialist"),
    (1500, "Engineer"),
    (3000, "Architect"),
    (6000, "Root"),
)

#: XP per completed objective, by lab difficulty (labs without one count as entry).
OBJECTIVE_XP = {"entry": 10, "intermediate": 15, "advanced": 20, "expert": 25}
NO_HINTS_XP = 20
CLEAN_RUN_XP = 15
BEAT_CLOCK_XP = 25
REPLAY_PERCENT = 25
QUIZ_XP_PER_CORRECT = 2
PERFECT_QUIZ_XP = 10
PERFECT_QUIZ_MIN = 5
LESSON_XP = 10
SPEEDRUN_XP_PER_RUNG = 2
#: The levels of an exam topic, from 1: (name, what it takes, XP). The website works the level out
#: from your answers and labs (``core/exams.js``).
TOPIC_LEVELS: tuple[tuple[str, str, int], ...] = (
    ("Covered", "Answer every question of the topic and clear its labs", 25),
    ("Understood", "Covered, and your last answer is right on 80% of the questions", 50),
    ("Mastered", "Covered, and 80% of the questions right again on later days", 100),
)
#: Exam topic keys: ``<exam>/<topic>``.
TOPIC_KEY = re.compile(r"^[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9.-]*$")
#: Academy lesson keys: ``<section>/<slug>``.
LESSON_KEY = re.compile(r"^[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*$")

#: Achievement keys: ``<set>/<id>`` (see :mod:`sparkquill.achievements`).
ACHIEVEMENT_KEY = re.compile(r"[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*")

#: Every badge, in display order: (id, name, how to earn it).
BADGES: tuple[tuple[str, str, str], ...] = (
    ("first-root", "First root", "Clear any lab"),
    ("no-hints", "No hints needed", "Clear a lab without a hint"),
    ("clean-run", "Clean run", "Clear a lab without a wrong command"),
    ("beat-the-clock", "Beat the clock", "Clear a timed lab in under half its time"),
    ("polyglot", "Polyglot", "Clear labs in 3 different shells or languages"),
    ("cross-platform", "Cross-platform", "Clear a Linux, a macOS and a Windows lab"),
    ("code-runner", "Code runner", "Clear a Python, a C# and a Rust lab"),
    ("lab-regular", "Lab regular", "Clear 10 different labs"),
    ("flawless", "Flawless", "Score 100% on a quiz of 10 or more questions"),
    ("on-a-roll", "On a roll", "Study 3 days in a row"),
    ("week-streak", "Week streak", "Study 7 days in a row"),
    ("first-lesson", "Class is in", "Finish an Academy lesson"),
    ("bookworm", "Bookworm", "Finish 10 Academy lessons"),
    ("speed-demon", "Speed demon", "Finish a speed-run ladder without losing a life"),
    ("on-the-map", "On the map", "Cover an exam topic: every question answered, every lab cleared"),
    ("it-clicked", "It clicked", "Understand an exam topic: cover it with 80% right"),
    ("burned-in", "Burned in", "Master an exam topic: 80% right again on later days"),
    ("cartographer", "Cartographer", "Understand 10 exam topics"),
)
BADGE_IDS = tuple(b[0] for b in BADGES)


def new_profile() -> dict[str, Any]:
    """An empty profile."""
    return {"version": PROFILE_VERSION, "xp": 0, "cleared": [], "shells": [], "platforms": [], "quizzes": 0,
            "streak": {"days": 0, "best": 0, "last": None}, "badges": [], "lessons": [], "topics": {}, "achievements": {}, "actions": []}


def _strings(value: Any, allowed: tuple[str, ...] | None = None) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for v in value:
        if isinstance(v, str) and v and len(v) <= 64 and v not in out and (allowed is None or v in allowed):
            out.append(v)
    return out


def _count(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _day(value: Any) -> str | None:
    """A real calendar date ``YYYY-MM-DD`` from 1970 on, or ``None``."""
    if not isinstance(value, str) or not _DAY.fullmatch(value) or value < "1970":
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def normalise_profile(raw: Any) -> dict[str, Any]:
    """Clean a stored profile: anything missing or damaged falls back to its empty value.

    Profiles come from browser storage or a file someone could edit, so they are never trusted.
    """
    p = new_profile()
    if not isinstance(raw, dict) or raw.get("version") != PROFILE_VERSION:
        return p
    p["xp"] = _count(raw.get("xp"))
    p["cleared"] = _strings(raw.get("cleared"))
    p["shells"] = _strings(raw.get("shells"))
    p["platforms"] = _strings(raw.get("platforms"))
    p["quizzes"] = _count(raw.get("quizzes"))
    s = raw.get("streak") if isinstance(raw.get("streak"), dict) else {}
    p["streak"] = {"days": _count(s.get("days")), "best": _count(s.get("best")), "last": _day(s.get("last"))}
    p["badges"] = _strings(raw.get("badges"), BADGE_IDS)
    p["lessons"] = [k for k in _strings(raw.get("lessons")) if LESSON_KEY.match(k)]
    topics = raw.get("topics") if isinstance(raw.get("topics"), dict) else {}
    p["topics"] = {k: v for k, v in topics.items() if _is_topic(k, v)}
    won = raw.get("achievements") if isinstance(raw.get("achievements"), dict) else {}
    p["achievements"] = {k: v for k, v in won.items() if _is_achievement(k) and _day(v)}
    p["actions"] = _strings(raw.get("actions"))
    return p


def _is_achievement(key: Any) -> bool:
    return isinstance(key, str) and len(key) <= 64 and bool(ACHIEVEMENT_KEY.fullmatch(key))


def _is_topic(key: Any, level: Any) -> bool:
    return (isinstance(key, str) and len(key) <= 64 and bool(TOPIC_KEY.fullmatch(key))
            and isinstance(level, int) and not isinstance(level, bool) and 1 <= level <= len(TOPIC_LEVELS))


def rank(xp: int) -> dict[str, Any]:
    """The rank for an XP total: ``{"level", "name", "floor", "next", "progress"}``.

    ``next`` is the XP of the next rank (``None`` at the top) and ``progress``
    is how far through this rank you are, as a whole percent.
    """
    xp = _count(xp)
    level = 0
    for i, (floor, _) in enumerate(RANKS):
        if xp >= floor:
            level = i
    floor, name = RANKS[level]
    nxt = RANKS[level + 1][0] if level + 1 < len(RANKS) else None
    progress = 100 if nxt is None else (xp - floor) * 100 // (nxt - floor)
    return {"level": level + 1, "name": name, "floor": floor, "next": nxt, "progress": progress}


def lab_xp(lab: dict[str, Any], results: dict[str, Any], seconds: float | None = None, *,
           replay: bool = False) -> dict[str, Any]:
    """XP for one lab run: ``{"xp", "parts": [{"label", "xp"}], "replay"}``.

    ``results`` is ``LabSession.results()``; ``seconds`` is how long the run
    took (used for the beat-the-clock bonus). ``replay=True`` when the lab was
    cleared before, which earns :data:`REPLAY_PERCENT` percent.
    """
    per = OBJECTIVE_XP.get(lab.get("difficulty") or "entry", OBJECTIVE_XP["entry"])
    done = _count(results.get("done"))
    parts: list[dict[str, Any]] = []
    if done:
        parts.append({"label": f"{done} objective{'s' if done != 1 else ''} × {per}", "xp": done * per})
    if results.get("complete"):
        parts.append({"label": "Lab cleared", "xp": done * per // 2})
        if _count(results.get("hints")) == 0:
            parts.append({"label": "No hints", "xp": NO_HINTS_XP})
        if _count(results.get("misses")) == 0:
            parts.append({"label": "Clean run", "xp": CLEAN_RUN_XP})
        if beat_the_clock(lab, results, seconds):
            parts.append({"label": "Beat the clock", "xp": BEAT_CLOCK_XP})
    total = sum(p["xp"] for p in parts)
    if replay and total:
        total = total * REPLAY_PERCENT // 100
    return {"xp": total, "parts": parts, "replay": bool(replay)}


def beat_the_clock(lab: dict[str, Any], results: dict[str, Any], seconds: float | None) -> bool:
    """Cleared a timed lab in under half its time limit."""
    limit = lab.get("timeLimit")
    if not limit or not results.get("complete") or results.get("timedOut") or not results.get("timed", True):
        return False
    return isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and 0 <= seconds * 2 < limit


def quiz_xp(correct: int, total: int) -> dict[str, Any]:
    """XP for a finished quiz: :data:`QUIZ_XP_PER_CORRECT` per correct answer, plus a perfect-score bonus."""
    correct, total = _count(correct), _count(total)
    parts = []
    if correct:
        parts.append({"label": f"{correct} correct × {QUIZ_XP_PER_CORRECT}", "xp": correct * QUIZ_XP_PER_CORRECT})
    if total >= PERFECT_QUIZ_MIN and correct == total:
        parts.append({"label": "Perfect score", "xp": PERFECT_QUIZ_XP})
    return {"xp": sum(p["xp"] for p in parts), "parts": parts, "replay": False}


def _streak(streak: dict[str, Any], today: str) -> dict[str, Any]:
    last = streak["last"]
    if last == today:
        return streak
    days = 1
    if last is not None and (date.fromisoformat(today) - date.fromisoformat(last)).days == 1:
        days = streak["days"] + 1
    return {"days": days, "best": max(streak["best"], days), "last": today}


def _earned(p: dict[str, Any], event: dict[str, Any]) -> list[str]:
    """Badges the profile qualifies for after ``event``."""
    have = []
    cleared = event.get("cleared", False)
    if p["cleared"]:
        have.append("first-root")
    if cleared and event.get("hints") == 0:
        have.append("no-hints")
    if cleared and event.get("misses") == 0:
        have.append("clean-run")
    if cleared and event.get("beatClock"):
        have.append("beat-the-clock")
    if len(p["shells"]) >= 3:
        have.append("polyglot")
    if all(x in p["platforms"] for x in ("linux", "macos", "windows")):
        have.append("cross-platform")
    if all(x in p["shells"] for x in ("python", "csharp", "rust")):
        have.append("code-runner")
    if len(p["cleared"]) >= 10:
        have.append("lab-regular")
    if event.get("flawless"):
        have.append("flawless")
    if p["streak"]["days"] >= 3:
        have.append("on-a-roll")
    if p["streak"]["days"] >= 7:
        have.append("week-streak")
    if p["lessons"]:
        have.append("first-lesson")
    if len(p["lessons"]) >= 10:
        have.append("bookworm")
    if event.get("cleanSpeedrun"):
        have.append("speed-demon")
    levels = list(p["topics"].values())
    if levels:
        have.append("on-the-map")
    if any(n >= 2 for n in levels):
        have.append("it-clicked")
    if any(n >= 3 for n in levels):
        have.append("burned-in")
    if sum(n >= 2 for n in levels) >= 10:
        have.append("cartographer")
    return have


def _finish(before: dict[str, Any], p: dict[str, Any], award: dict[str, Any], event: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    p["xp"] += award["xp"]
    new = [b for b in _earned(p, event) if b not in p["badges"]]
    p["badges"] = [b for b in BADGE_IDS if b in p["badges"] or b in new]
    r_before, r_after = rank(before["xp"]), rank(p["xp"])
    return p, {**award, "badges": new, "rank": r_after, "rankUp": r_after["level"] > r_before["level"],
               "streak": p["streak"]["days"]}


def record_lab(profile: Any, lab: dict[str, Any], results: dict[str, Any], seconds: float | None,
               today: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Add a lab run to a profile. Returns ``(new_profile, award)``.

    ``today`` is the player's local date as ``YYYY-MM-DD`` (for the streak).
    ``award`` holds ``xp``, ``parts``, ``replay``, new ``badges``, the new
    ``rank``, ``rankUp`` and the ``streak`` length.
    """
    before = normalise_profile(profile)
    p = copy.deepcopy(before)
    p["streak"] = _streak(p["streak"], _day(today) or date.today().isoformat())
    cleared = bool(results.get("complete"))
    award = lab_xp(lab, results, seconds, replay=cleared and lab["id"] in p["cleared"])
    if cleared:
        for key, value in (("cleared", lab["id"]), ("shells", lab["shell"]), ("platforms", lab["platform"])):
            if value not in p[key]:
                p[key].append(value)
    event = {"cleared": cleared, "hints": _count(results.get("hints")), "misses": _count(results.get("misses")),
             "beatClock": beat_the_clock(lab, results, seconds)}
    return _finish(before, p, award, event)


def record_quiz(profile: Any, correct: int, total: int, today: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Add a finished quiz to a profile. Returns ``(new_profile, award)`` like :func:`record_lab`."""
    before = normalise_profile(profile)
    p = copy.deepcopy(before)
    p["streak"] = _streak(p["streak"], _day(today) or date.today().isoformat())
    p["quizzes"] += 1
    award = quiz_xp(correct, total)
    event = {"flawless": _count(total) >= 10 and _count(correct) == _count(total)}
    return _finish(before, p, award, event)


def streak_days(profile: Any, today: str) -> int:
    """The running streak in days as of ``today``: 0 once a whole day has gone by without studying."""
    streak = normalise_profile(profile)["streak"]
    now = _day(today)
    if streak["last"] is None or now is None:
        return 0
    return streak["days"] if (date.fromisoformat(now) - date.fromisoformat(streak["last"])).days <= 1 else 0


def record_speedrun(profile: Any, solved: int, clean: bool, today: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Add a speed run to a profile. Returns ``(new_profile, award)`` like :func:`record_lab`.

    ``solved`` counts the commands answered right; ``clean`` is a whole ladder on the clock without losing a life.
    """
    before = normalise_profile(profile)
    p = copy.deepcopy(before)
    p["streak"] = _streak(p["streak"], _day(today) or date.today().isoformat())
    solved = _count(solved)
    parts = [{"label": f"{solved} command{'s' if solved != 1 else ''} × {SPEEDRUN_XP_PER_RUNG}", "xp": solved * SPEEDRUN_XP_PER_RUNG}] if solved else []
    award = {"xp": solved * SPEEDRUN_XP_PER_RUNG, "parts": parts, "replay": False}
    return _finish(before, p, award, {"cleanSpeedrun": clean is True})


def record_lesson(profile: Any, key: str, today: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Mark an Academy lesson done. Returns ``(new_profile, award)`` like :func:`record_lab`.

    ``key`` is ``<section>/<slug>``. Only the first time earns XP; marking it again is a replay worth 0.
    """
    if not isinstance(key, str) or len(key) > 64 or not LESSON_KEY.match(key):
        raise InvalidArgumentError(f"Not a lesson key: {key!r}.", hint="Lesson keys look like sentinel/s02-parsing-log-lines.")
    before = normalise_profile(profile)
    p = copy.deepcopy(before)
    p["streak"] = _streak(p["streak"], _day(today) or date.today().isoformat())
    replay = key in p["lessons"]
    parts = [] if replay else [{"label": "Lesson done", "xp": LESSON_XP}]
    if not replay:
        p["lessons"].append(key)
    award = {"xp": sum(x["xp"] for x in parts), "parts": parts, "replay": replay}
    return _finish(before, p, award, {})


def record_topics(profile: Any, levels: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Keep the levels reached in exam topics. Returns ``(new_profile, award)`` like :func:`record_lab`.

    ``levels`` maps ``<exam>/<topic>`` to a level of :data:`TOPIC_LEVELS` (1 to 3). A level never goes
    down, also when a topic gets new questions, and each one earns its XP once. ``award["topics"]``
    holds the levels that are new. The streak stays as it is: the run that got you here counted already.
    """
    if not isinstance(levels, dict) or not all(_is_topic(k, v) for k, v in levels.items()):
        raise InvalidArgumentError("Not a list of topic levels.", hint='Topic levels look like {"ccna/1.1": 2}.')
    before = normalise_profile(profile)
    p = copy.deepcopy(before)
    new = {k: v for k, v in levels.items() if v > p["topics"].get(k, 0)}
    parts = []
    for n, (name, _, xp) in enumerate(TOPIC_LEVELS, 1):
        count = sum(before["topics"].get(k, 0) < n <= v for k, v in new.items())
        if count:
            parts.append({"label": f"{count} topic{'s' if count != 1 else ''} {name.lower()} × {xp}", "xp": count * xp})
    p["topics"].update(new)
    award = {"xp": sum(x["xp"] for x in parts), "parts": parts, "replay": False, "topics": new}
    return _finish(before, p, award, {})


def record_achievements(profile: Any, earned: Any, today: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Unlock achievements. Returns ``(new_profile, award)`` like :func:`record_lab`.

    ``earned`` maps ``<set>/<id>`` to its XP. One that was unlocked before is left out, so each pays
    once. ``award["achievements"]`` lists the new ones. The streak stays as it is.
    """
    if not isinstance(earned, dict) or not all(_is_achievement(k) and _count(v) == v and not isinstance(v, bool) for k, v in earned.items()):
        raise InvalidArgumentError("Not a list of achievements.", hint='Achievements look like {"kql-hunting/spray-spotter": 15}.')
    before = normalise_profile(profile)
    p = copy.deepcopy(before)
    new = [k for k in earned if k not in p["achievements"]]
    xp = sum(earned[k] for k in new)
    parts = [{"label": f"{len(new)} achievement{'s' if len(new) != 1 else ''}", "xp": xp}] if new else []
    p["achievements"].update({k: _day(today) or date.today().isoformat() for k in new})
    return _finish(before, p, {"xp": xp, "parts": parts, "replay": False, "achievements": new}, {})


def merge_profiles(current: Any, incoming: Any) -> dict[str, Any]:
    """Combine two profiles, for importing a backup: nothing earned on either side is lost.

    XP, quizzes and the best streak take the larger value; cleared labs, shells, platforms,
    badges and lessons are joined (``current``'s first); an exam topic keeps its higher level and an achievement
    its earlier day; the running streak comes from
    whichever profile was played on the later day (the longer one on a tie).
    """
    a, b = normalise_profile(current), normalise_profile(incoming)
    p = copy.deepcopy(a)
    p["xp"] = max(a["xp"], b["xp"])
    p["quizzes"] = max(a["quizzes"], b["quizzes"])
    for k in ("cleared", "shells", "platforms", "badges", "lessons", "actions"):
        p[k] = a[k] + [v for v in b[k] if v not in a[k]]
    p["topics"] = {k: max(a["topics"].get(k, 0), b["topics"].get(k, 0)) for k in (*a["topics"], *b["topics"])}
    p["achievements"] = {k: min(x["achievements"][k] for x in (a, b) if k in x["achievements"])
                         for k in (*a["achievements"], *b["achievements"])}
    sa, sb = a["streak"], b["streak"]
    newer = sb if (sb["last"] or "") > (sa["last"] or "") or (sb["last"] == sa["last"] and sb["days"] > sa["days"]) else sa
    p["streak"] = {"days": newer["days"], "best": max(sa["best"], sb["best"], newer["days"]), "last": newer["last"]}
    return p


# --------------------------------------------------------------------------- the profile file (terminal only)

def profile_path() -> "Path":
    """Where ``sparkquill`` keeps your profile: ``$SPARKQUILL_HOME/profile.json``, else ``~/.sparkquill/profile.json``."""
    import os
    from pathlib import Path
    home = os.environ.get("SPARKQUILL_HOME")
    return (Path(home) if home else Path.home() / ".sparkquill") / "profile.json"


def load_profile(path: Any = None) -> dict[str, Any]:
    """Read the profile file (a new profile if there is none yet).

    Raises :class:`~sparkquill.errors.StorageError` (``SQ_STORAGE_CORRUPT``) if
    the file is not JSON, so a damaged profile is never silently replaced.
    """
    import json
    from pathlib import Path
    from .errors import ErrorCode, StorageError
    p = Path(path) if path is not None else profile_path()
    if not p.exists():
        return new_profile()
    try:
        return normalise_profile(json.loads(p.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise StorageError(f"Your profile at {p} cannot be read.", code=ErrorCode.STORAGE_CORRUPT,
                           hint="Fix or delete the file, or run: sparkquill profile --reset",
                           details={"path": str(p)}) from err


def save_profile(profile: Any, path: Any = None) -> Any:
    """Write the profile file atomically. Returns its path."""
    import json
    from .files import write_text_atomic
    return write_text_atomic(path if path is not None else profile_path(),
                             json.dumps(normalise_profile(profile), indent=2) + "\n")


def badge_info(badge_id: str) -> dict[str, str]:
    """``{"id", "name", "description"}`` for a badge id."""
    for bid, name, how in BADGES:
        if bid == badge_id:
            return {"id": bid, "name": name, "description": how}
    raise InvalidArgumentError(f"Unknown badge {badge_id!r}.")


# --------------------------------------------------------------------------- backups (the same file as the website's)

def export_backup(profile: Any, exported_at: str | None = None) -> dict[str, Any]:
    """A ``sparkquill.backup/1`` file for ``profile``. It has no notes and no ``saved`` part: only the browser keeps those."""
    from datetime import datetime, timezone
    at = exported_at or datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return {"schema": BACKUP_SCHEMA, "exportedAt": at, "profile": normalise_profile(profile),
            "academy": {"done": {}, "notes": {}}}


def check_backup(raw: Any) -> dict[str, Any]:
    """Return the profile in a backup file (from the website or :func:`export_backup`).

    Raises :class:`~sparkquill.errors.ImportExportError` listing every problem. The Academy part
    must be an object, and so must ``saved`` (the browser's other study data, not in every file), but
    what is in them is left alone: the terminal has nowhere to keep it.
    """
    from .errors import ImportExportError
    if not isinstance(raw, dict):
        raise ImportExportError("This is not a SparkQuill backup.", details={"issues": [{"path": "file", "message": "must be a JSON object"}]})
    if raw.get("schema") == "sparkquill.academy-notes/1":
        raise ImportExportError("This is an Academy notes file, not a backup.",
                                hint="Import it on the website's Academy page, under Your notes.")
    issues = []
    if raw.get("schema") != BACKUP_SCHEMA:
        issues.append({"path": "schema", "message": f'must be "{BACKUP_SCHEMA}"'})
    issues += [{"path": k, "message": "is not allowed"} for k in raw if k not in ("schema", "exportedAt", "profile", "academy", "saved")]
    if not isinstance(raw.get("profile"), dict) or raw["profile"].get("version") != PROFILE_VERSION:
        issues.append({"path": "profile", "message": f'must be a profile object with "version": {PROFILE_VERSION}'})
    if not isinstance(raw.get("academy"), dict):
        issues.append({"path": "academy", "message": "must be an object with done and notes"})
    if "saved" in raw and not isinstance(raw["saved"], dict):
        issues.append({"path": "saved", "message": "must be an object"})
    if issues:
        shown = "; ".join(f"{i['path']}: {i['message']}" for i in issues[:5])
        raise ImportExportError(f"The backup was refused. {shown}", details={"issues": issues})
    return normalise_profile(raw["profile"])


__all__ = [
    "PROFILE_VERSION", "RANKS", "BADGES", "new_profile", "normalise_profile", "rank", "lab_xp", "quiz_xp",
    "beat_the_clock", "record_lab", "record_quiz", "record_lesson", "record_topics", "record_achievements", "TOPIC_LEVELS", "badge_info", "profile_path", "load_profile", "save_profile",
    "merge_profiles", "BACKUP_SCHEMA", "export_backup", "check_backup",
]
