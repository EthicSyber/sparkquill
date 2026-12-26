"""Play a deck in the terminal, with the same cyber look as the website.

Colour follows the usual conventions: ``NO_COLOR`` turns it off,
``FORCE_COLOR`` turns it on, otherwise it is on only for a real terminal.
Input and output are injectable so the quiz can be tested.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import textwrap
import time
from contextlib import contextmanager
from typing import Any, Callable, Iterator, TextIO

from .engine import QuizSession
from .errors import ErrorCode, QuizStateError
from .mathkit.tex import plain_text
from .models import Deck

CODES = {"cyan": "38;5;51", "magenta": "38;5;199", "lime": "38;5;48", "amber": "38;5;214",
         "red": "38;5;203", "muted": "38;5;245", "bold": "1", "reset": "0"}
KEYS = "12345678"
_ANSI = re.compile("\x1b\\[[0-9;]*m")


def colour_enabled(stream: TextIO) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(stream, "isatty") and stream.isatty()


#: Text is never wrapped narrower than this, however small the terminal says it is.
MIN_WIDTH = 20


class Console:
    def __init__(self, out: TextIO | None = None, colour: bool | None = None, width: int | None = None):
        self.out = out or sys.stdout
        self.colour = colour_enabled(self.out) if colour is None else colour
        # A terminal can report 0 columns. Python 3.10 passes that on, later versions use the fallback.
        self.width = width or min(max(shutil.get_terminal_size((88, 24)).columns or 88, MIN_WIDTH), 100)

    def paint(self, text: str, *styles: str) -> str:
        if not self.colour or not styles:
            return text
        return "".join(f"\x1b[{CODES[s]}m" for s in styles) + text + "\x1b[0m"

    def line(self, text: str = "", *styles: str) -> None:
        self.out.write(self.paint(text, *styles) + "\n")

    def wrap(self, text: str, indent: str = "", *styles: str) -> None:
        """Word-wrap ``text``; continuation lines line up under the first line's text."""
        text = plain_text(text)
        hang = " " * len(indent)
        first = True
        for para in text.split("\n"):
            lines = textwrap.wrap(para, self.width - len(indent)) or [""]
            for ln in lines:
                self.line((indent if first else hang) + ln, *styles)
                first = False

    def rule(self, label: str = "") -> None:
        bar = "─" * max(4, self.width - len(label) - 4)
        self.line(f"── {label} {bar}" if label else "─" * self.width, "muted")

    def exhibit(self, code: str) -> None:
        self.line(" EXHIBIT ", "bold", "lime")
        for ln in code.split("\n"):
            self.line("│ " + ln, "lime")


def parse_choice(raw: str, count: int, multi: bool) -> list[int]:
    """Turn "2", "b", "1 3" or "A,C" into 0-based indexes. Raises QuizStateError."""
    tokens = [t for t in raw.replace(",", " ").split() if t]
    picks: list[int] = []
    for t in tokens:
        t = t.upper()
        if t in KEYS[:count]:
            idx = KEYS.index(t)
        elif len(t) == 1 and "A" <= t <= "H" and ord(t) - 65 < count:
            idx = ord(t) - 65
        else:
            raise QuizStateError(f'"{t}" is not one of the choices.', code=ErrorCode.QUIZ_ANSWER_INVALID)
        if idx not in picks:
            picks.append(idx)
    if not picks:
        raise QuizStateError("Pick a choice first.", code=ErrorCode.QUIZ_ANSWER_INVALID)
    if not multi and len(picks) > 1:
        raise QuizStateError("Only one choice can be selected.", code=ErrorCode.QUIZ_ANSWER_INVALID)
    return picks


OPTION_KEYS = "ABCDEFGHIJKLMNOP"


def parse_pairs(raw: str, q, shown) -> dict[str, str]:
    """Turn "B A C" (an option letter for each choice, in the order shown) into ``{choice id: option}``."""
    picks = raw.replace(",", " ").upper().split()
    keys = OPTION_KEYS[: len(q.options)]
    for t in picks:
        if len(t) != 1 or t not in keys:
            raise QuizStateError(f'"{t}" is not one of the options.', code=ErrorCode.QUIZ_ANSWER_INVALID)
    if len(picks) != len(shown):
        raise QuizStateError(f"Type {len(shown)} letters, one for each line.", code=ErrorCode.QUIZ_ANSWER_INVALID)
    return {c.id: q.options[keys.index(t)] for c, t in zip(shown, picks)}


def _show_choices(c: Console, q, shown) -> None:
    for i, ch in enumerate(shown):
        c.wrap(ch.text, f"  [{KEYS[i]}] ")
    if q.is_ordering:
        c.line(f"  type the numbers in the right order, such as {' '.join(KEYS[: len(shown)])}", "muted")
    if q.is_matching:
        for key, option in zip(OPTION_KEYS, q.options):
            c.wrap(option, f"      {key}  ", "cyan")
        c.line(f"  type a letter for each number, in order, such as {' '.join('A' for _ in shown)}", "muted")


def _picked(raw: str, q, shown):
    """What the player typed, as :meth:`QuizSession.answer` wants it."""
    if q.is_command:
        return raw
    if q.is_matching:
        return parse_pairs(raw, q, shown)
    return [shown[i].id for i in parse_choice(raw, len(shown), q.is_multi or q.is_ordering)]


def _read_typed(c: Console, q, read: Callable[[str], str], style: str) -> str:
    """One typed answer. A multiline one ends with an empty line. Raises EOFError like ``read``."""
    shell = q.shell or DEFAULT_SHELL.get(q.language, ">")
    first = read(c.paint(f"{shell} ", style))
    if not q.multiline or first.strip().lower() in TYPED_QUIT:
        return first
    lines = [first]
    while lines[-1].strip():
        lines.append(read(c.paint(f"{'.' * len(shell)} ", style)))
        if lines[-1].strip().lower() in TYPED_QUIT:
            return lines[-1]
    return "\n".join(lines)


#: Typed answers can be "q", so they quit with ":q" (or Ctrl-D).
TYPED_QUIT = (":q", ":quit", ":exit")
DEFAULT_SHELL = {"cisco-ios": "Router#", "bash": "$", "powershell": "PS>", "python": ">>>",
                 "csharp": ">", "javascript": ">", "sql": "SQL>", "kql": "KQL>"}


def _ask_typed(c: Console, session: QuizSession, q, read: Callable[[str], str], elapsed: Callable[[], float]):
    """Read a typed answer for a command question; None means the player quit."""
    label = q.language.replace("cisco-ios", "Cisco IOS") if q.language else "math, such as 3/4, x^2 or sqrt(2)" if q.is_math else "terminal"
    c.line(f"  type your answer · {label} · {'an empty line' if q.multiline else 'Enter'} to run", "muted")
    while True:
        try:
            raw = _read_typed(c, q, read, "lime")
        except EOFError:
            return None
        if raw.strip().lower() in TYPED_QUIT:
            return None
        try:
            return session.answer(raw, elapsed=elapsed())
        except QuizStateError as err:
            c.line(err.message, "red")


def _briefing(c: Console, text: str, read: Callable[[str], str], ready: str) -> bool:
    """Show a lesson. Returns False if the player quit instead of pressing Enter."""
    c.line(" BRIEFING ", "bold", "magenta")
    for para in plain_text(text).split("\n"):
        for ln in textwrap.wrap(para, c.width - 2, drop_whitespace=False) or [""]:
            c.line(f"│ {ln.rstrip()}".rstrip(), "magenta")
    try:
        raw = read(c.paint(f"{ready} ", "muted"))
    except EOFError:
        return False
    return raw.strip().lower() not in ("q", ":q", "quit", "exit")


def _time_out(c: Console, limit: int, took: float) -> None:
    c.line(f"TIME OUT  answered in {took:.0f}s, the limit is {limit}s", "bold", "amber")


def _show_typed(c: Console, q, outcome) -> None:
    if outcome.correct:
        c.line("ACCESS GRANTED  correct", "bold", "lime")
    else:
        c.line("ACCESS DENIED", "bold", "red")
        label = "Example" if q.example else "Pattern" if q.match == "regex" else "Accepted"
        for a in (q.right_text,) if q.example or q.is_math else q.accept:
            c.wrap(f"{label}:\n{a}" if "\n" in a else f"{label}: {a}", "  ", "lime")
    if q.explanation:
        c.wrap(q.explanation, "  ", "muted")


def play(deck: Deck, session: QuizSession, *, console: Console | None = None,
         read: Callable[[str], str] = input, clock: Callable[[], float] = time.monotonic) -> int:
    """Run the quiz. Returns the percentage scored (or -1 if the player quit).

    Questions with a ``lesson`` show it first (unless the run has lessons off).
    On timed questions the clock starts after the lesson; an answer that takes
    longer than the limit is shown as TIME OUT and counts as wrong.

    An exam (``exam_minutes``) marks nothing until the end, shows the time left
    with each question, and ``q`` hands it in. An answer given after the clock
    ran out is not counted.
    """
    if session.exam_minutes is not None:
        return _play_exam(deck, session, console or Console(), read, clock)
    c = console or Console()
    c.line()
    c.line("⚡ SPARKQUILL", "bold", "cyan")
    typed = any(q.is_command for q in deck.questions)
    c.line(f"// {deck.title} · {session.total} questions · q to quit"
           + (" (:q on typed questions)" if typed else ""), "magenta")
    while not session.is_complete:
        number, q, shown = session.current()
        c.line()
        c.rule(f"Q {number}/{session.total} · score {session.score}")
        limit = session.time_limit(q)
        if q.lesson and session.lessons:
            ready = "Enter to start the clock" if limit else "Enter for the question"
            if not _briefing(c, q.lesson, read, ready):
                c.line("Run paused. Nothing was saved.", "amber")
                return -1
        meta = " · ".join(x for x in (q.category, q.difficulty.title() if q.difficulty else "",
                                      f"select {len(q.answer)}" if q.is_multi else "",
                                      "put in order" if q.is_ordering else "match" if q.is_matching else "",
                                      f"⏱ {limit}s" if limit else "") if x)
        if meta:
            c.line(meta, "muted")
        c.wrap(q.prompt, "", "bold")
        if q.code:
            c.exhibit(q.code)
        if q.image:
            c.wrap(q.image_alt, "  [picture] ", "cyan")
        if q.graph:
            c.wrap(q.graph_alt, "  [graph] ", "cyan")
        started = clock()

        def elapsed() -> float:
            return max(0.0, clock() - started)
        if q.is_command:
            outcome = _ask_typed(c, session, q, read, elapsed)
            if outcome is None:
                c.line("Run paused. Nothing was saved.", "amber")
                return -1
            if outcome.timed_out and limit:
                _time_out(c, limit, elapsed())
            _show_typed(c, q, outcome)
            session.next()
            continue
        _show_choices(c, q, shown)
        while True:
            try:
                raw = read(c.paint("> ", "cyan"))
            except EOFError:
                raw = "q"
            if raw.strip().lower() in ("q", "quit", "exit"):
                c.line("Run paused. Nothing was saved.", "amber")
                return -1
            try:
                outcome = session.answer(_picked(raw, q, shown), elapsed=elapsed())
                break
            except QuizStateError as err:
                c.line(err.message, "red")
        if outcome.timed_out and limit:
            _time_out(c, limit, elapsed())
        if outcome.correct:
            c.line("ACCESS GRANTED  correct", "bold", "lime")
        else:
            c.line("ACCESS DENIED", "bold", "red")
            c.wrap(f"Answer: {q.right_text}", "  ", "lime")
        if q.explanation:
            c.wrap(q.explanation, "  ", "muted")
        session.next()
    return _show_results(c, session)


def _play_exam(deck: Deck, session: QuizSession, c: Console, read: Callable[[str], str],
               clock: Callable[[], float]) -> int:
    ends = clock() + (session.exam_ends_at or 0) - time.time()
    typed = any(q.is_command for q in deck.questions)
    c.line()
    c.line("⚡ SPARKQUILL MOCK EXAM" if session.state["settings"].get("mock") else "⚡ SPARKQUILL EXAM", "bold", "cyan")
    c.line(f"// {deck.title} · {session.total} questions · {session.exam_minutes} minutes · q to hand it in"
           + (" (:q on typed questions)" if typed else ""), "magenta")
    c.line("No answer is marked until the end, and there is no going back.", "muted")
    while not session.is_complete:
        number, q, shown = session.current()
        c.line()
        c.rule(f"Q {number}/{session.total} · {_clock(max(0.0, ends - clock()))} left")
        if q.is_multi:
            c.line(f"select {len(q.answer)}", "muted")
        c.wrap(q.prompt, "", "bold")
        if q.code:
            c.exhibit(q.code)
        if q.image:
            c.wrap(q.image_alt, "  [picture] ", "cyan")
        if q.graph:
            c.wrap(q.graph_alt, "  [graph] ", "cyan")
        if q.multiline:
            c.line("  an empty line ends your answer", "muted")
        _show_choices(c, q, shown)
        started = clock()
        while not session.is_answered:
            try:
                raw = _read_typed(c, q, read, "cyan") if q.is_command else read(c.paint("> ", "cyan"))
            except EOFError:
                raw = ":q"
            if raw.strip().lower() in (TYPED_QUIT if q.is_command else ("q", "quit", "exit", ":q")):
                session.finish()
                break
            if clock() > ends:
                c.line("TIME OUT  The clock ran out, so that answer does not count.", "bold", "red")
                session.finish()
                break
            try:
                session.answer(_picked(raw, q, shown), elapsed=max(0.0, clock() - started))
            except QuizStateError as err:
                c.line(err.message, "red")
        if not session.is_complete:
            session.next()
    percent = _show_results(c, session)
    missed = [m for m in session.results().missed if m[0].id not in session.results().unanswered]
    if missed:
        c.line()
        c.rule("REVIEW")
    for q, chosen, text in missed:
        c.wrap(q.prompt, "", "bold")
        given = text or (" → " if q.is_ordering else " + ").join(ch.text for ch in chosen)
        c.wrap(f"You: {given}", "  ", "red")
        c.wrap(f"Answer: {q.right_text}", "  ", "lime")
        if q.explanation:
            c.wrap(q.explanation, "  ", "muted")
        c.line()
    return percent


def _show_results(c: Console, session: QuizSession) -> int:
    r = session.results()
    c.line()
    c.rule("RUN COMPLETE" if session.exam_minutes is None else "EXAM COMPLETE")
    style = "lime" if r.percent >= 75 else "amber" if r.percent >= 50 else "red"
    c.line(f"{r.percent}%  ({r.score}/{r.total})", "bold", style)
    if r.timed_out:
        c.line(f"  {len(r.timed_out)} answer(s) ran out of time", "amber")
    if r.unanswered:
        c.line(f"  {len(r.unanswered)} question(s) not answered", "amber")
    if len(r.by_category) > 1:
        for name, v in sorted(r.by_category.items(), key=lambda kv: kv[1]["correct"] / kv[1]["total"]):
            filled = round(v["correct"] / v["total"] * 20)
            c.line(f"  {name[:28]:<28} {c.paint('█' * filled, 'cyan')}{'░' * (20 - filled)} {v['correct']}/{v['total']}")
    return r.percent


# --------------------------------------------------------------------------- Terminal Lab

SHELL_LABEL = {"bash": "bash", "zsh": "zsh", "cmd": "Command Prompt", "powershell": "PowerShell",
               "ios": "Cisco IOS", "python": "Python", "csharp": "C#", "rust": "Rust",
               "javascript": "JavaScript", "go": "Go"}
PLATFORM_LABEL = {"linux": "Linux", "macos": "macOS", "windows": "Windows", "cisco": "Cisco networking",
                  "any": "Code console"}


def _clock(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


@contextmanager
def _lab_input(session: Any) -> Iterator[Callable[[str], str]]:
    """``input`` with Tab completion from the lab, where the terminal and Python's readline allow it."""
    try:
        import readline
    except ImportError:  # Windows
        yield input
        return
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        yield input
        return
    shown = ""
    editline = "libedit" in (readline.__doc__ or "")

    def complete(_text: str, state: int) -> str | None:
        if state:
            return None
        typed = readline.get_line_buffer()
        line, choices = session.complete(typed)
        if choices and line == typed:
            sys.stdout.write("\n" + "  ".join(choices) + "\n" + shown.replace("\001", "").replace("\002", "") + typed)
            sys.stdout.flush()
        return line if line != typed else None

    def read(prompt: str) -> str:
        nonlocal shown
        # readline must know which characters of the prompt take no room; editline can't be told
        shown = _ANSI.sub("" if editline else "\001\\g<0>\002", prompt)
        return input(shown)

    before = readline.get_completer(), readline.get_completer_delims()
    readline.set_completer(complete)
    readline.set_completer_delims("")  # the lab looks at the whole line
    readline.parse_and_bind("bind ^I rl_complete" if editline else "tab: complete")
    try:
        yield read
    finally:
        readline.set_completer(before[0])
        readline.set_completer_delims(before[1])


def run_lab(session: Any, *, console: Console | None = None, read: Callable[[str], str] | None = None,
            clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """Play a Terminal Lab in the real terminal. Returns ``session.results()`` plus ``seconds``.

    ``session`` is a :class:`sparkquill.labs.LabSession`. With a time limit the
    clock starts after the briefing and the time left is shown before each prompt.
    """
    from .errors import LabStateError
    if read is None:
        with _lab_input(session) as typed:
            return run_lab(session, console=console, read=typed, clock=clock)
    c = console or Console()
    lab = session.lab
    c.line()
    c.line("⚡ SPARKQUILL TERMINAL LAB", "bold", "cyan")
    c.line(f"// {lab['title']} · {PLATFORM_LABEL[lab['platform']]} · {SHELL_LABEL[lab['shell']]}"
           + (f" · {_clock(session.time_limit)} on the clock" if session.time_limit else ""), "magenta")
    c.line()
    ready = "Enter to start the clock" if session.time_limit else "Enter to open the terminal"
    if not _briefing(c, lab["briefing"], read, ready):
        c.line("Lab closed.", "amber")
        return {**session.results(), "seconds": 0}
    c.line("OBJECTIVES", "bold", "cyan")
    for i, (obj, done) in enumerate(session.objectives()):
        c.wrap(obj["task"], f"  [{'x' if done else ' '}] {i + 1}. ")
    c.line("Every output is simulated. help lists the lab commands, Tab completes, exit leaves.", "muted")
    c.line()
    started = clock()
    left = (lambda: session.time_limit - (clock() - started)) if session.time_limit else None
    while not session.is_over:
        stamp = c.paint(f"[{_clock(left())}] ", "amber") if left else ""
        try:
            line = read(stamp + c.paint(session.prompt, "lime"))
            while session.needs_more(line):
                line += "\n" + read(c.paint(session.continuation, "lime"))
        except EOFError:
            c.line()
            break
        if left and left() <= 0:
            session.expire()
            break
        try:
            reply = session.run(line)
        except LabStateError as err:  # pragma: no cover - guarded by the time check above
            c.line(err.message, "red")
            break
        if reply.clear:
            c.out.write("\x1b[2J\x1b[H" if c.colour else "\n" * 3)
        if reply.output:
            for ln in reply.output.split("\n"):
                c.line(ln, "muted" if reply.kind in ("partial", "unknown") else "")
        for oid in reply.completed:
            obj = next(o for o in lab["objectives"] if o["id"] == oid)
            c.line(f"✓ OBJECTIVE COMPLETE  {obj['task']}  ({len(session.done)}/{session.total})", "bold", "lime")
            if obj.get("explanation"):
                c.wrap(obj["explanation"], "  ", "muted")
        if reply.kind == "exit":
            break
    seconds = clock() - started
    r = session.results()
    c.line()
    c.rule("LAB COMPLETE" if r["complete"] else "TIME UP" if r["timedOut"] else "LAB CLOSED")
    if r["complete"]:
        c.line(f"ROOT ACCESS  every objective done in {_clock(seconds)}", "bold", "lime")
    elif r["timedOut"]:
        c.line(f"CONNECTION DROPPED  time ran out with {r['done']}/{r['total']} objectives", "bold", "red")
    else:
        c.line(f"{r['done']}/{r['total']} objectives done", "amber")
    c.line(f"  hints used: {r['hints']} · wrong commands: {r['misses']} · commands typed: {r['commands']}", "muted")
    for obj, done in session.objectives():
        if not done:
            answer = obj["accept"][0] if obj.get("match") != "regex" else obj.get("hint", "see the hint")
            c.wrap(f"{obj['task']}  →  {answer}", "  ○ ", "muted")
    return {**r, "seconds": round(seconds, 1)}


# --------------------------------------------------------------------------- XP and badges

def _bar(percent: int, width: int = 20) -> str:
    filled = max(0, min(width, percent * width // 100))
    return "█" * filled + "░" * (width - filled)


def show_award(award: dict[str, Any], *, console: Console | None = None) -> None:
    """Print what a run earned: XP with its parts, rank progress, new badges and the streak."""
    from .gamify import badge_info
    c = console or Console()
    tag = "  (replay: 25%)" if award.get("replay") else ""
    c.line(f"+{award['xp']} XP{tag}", "bold", "magenta")
    for part in award["parts"]:
        c.line(f"  {part['label']:<24} +{part['xp']}", "muted")
    r = award["rank"]
    if award.get("rankUp"):
        c.line(f"RANK UP  level {r['level']}: {r['name']}", "bold", "amber")
    nxt = f"{r['next']} XP for the next rank" if r["next"] is not None else "top rank"
    c.line(f"  {r['name']} {c.paint(_bar(r['progress']), 'cyan')} {r['progress']}%  ({nxt})")
    for badge in award["badges"]:
        info = badge_info(badge)
        c.line(f"★ BADGE UNLOCKED  {info['name']}: {info['description']}", "bold", "lime")
    if award.get("streak", 0) > 1:
        c.line(f"  streak: {award['streak']} days in a row", "amber")


def show_achievements(sets: list[dict[str, Any]], award: dict[str, Any], *, console: Console | None = None) -> None:
    """Print the achievements a run unlocked (``award`` from :func:`~sparkquill.gamify.record_achievements`); nothing when there are none."""
    from .achievements import TIERS
    c = console or Console()
    for s in sets:
        for a in s["achievements"]:
            if f"{s['id']}/{a['id']}" in award["achievements"]:
                name, xp = TIERS[a["tier"]]
                c.line(f"⬢ ACHIEVEMENT UNLOCKED  {a['name']}  ({name}, +{xp} XP)", "bold", "cyan")
                c.wrap(a["about"], "  ", "muted")
    if award["achievements"] and award["rankUp"]:
        c.line(f"RANK UP  level {award['rank']['level']}: {award['rank']['name']}", "bold", "amber")


def show_profile(profile: dict[str, Any], *, console: Console | None = None) -> None:
    """Print a profile: rank, XP, streak, cleared labs and every badge (earned or locked)."""
    from datetime import date
    from .gamify import BADGES, TOPIC_LEVELS, normalise_profile, rank, streak_days
    c = console or Console()
    p = normalise_profile(profile)
    r = rank(p["xp"])
    c.line()
    c.line("⚡ SPARKQUILL OPERATOR PROFILE", "bold", "cyan")
    c.line(f"Level {r['level']}: {r['name']}  ·  {p['xp']} XP", "bold", "magenta")
    nxt = f"{r['next'] - p['xp']} XP to the next rank" if r["next"] is not None else "top rank reached"
    c.line(f"  {c.paint(_bar(r['progress']), 'cyan')} {r['progress']}%  ({nxt})")
    c.line(f"  labs cleared: {len(p['cleared'])} · quizzes finished: {p['quizzes']} · "
           f"streak: {streak_days(p, date.today().isoformat())} (best {p['streak']['best']})", "muted")
    if p["achievements"]:
        c.line(f"  achievements unlocked: {len(p['achievements'])} (see them with: sparkquill achievements)", "muted")
    if p["topics"]:
        levels = list(p["topics"].values())
        c.line("  exam topics: " + " · ".join(f"{sum(v >= n for v in levels)} {name.lower()}" for n, (name, _, _) in enumerate(TOPIC_LEVELS, 1)), "muted")
    c.line()
    c.line("BADGES", "bold", "cyan")
    for bid, name, how in BADGES:
        if bid in p["badges"]:
            c.line(f"  ★ {name:<16} {how}", "lime")
        else:
            c.line(f"  ☆ {name:<16} {how}", "muted")
