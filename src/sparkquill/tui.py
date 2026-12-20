"""Play a deck in the terminal, with the same cyber look as the website.

Colour follows the usual conventions: ``NO_COLOR`` turns it off,
``FORCE_COLOR`` turns it on, otherwise it is on only for a real terminal.
Input and output are injectable so the quiz can be tested.
"""
from __future__ import annotations

import os
import shutil
import sys
import textwrap
from typing import Callable, TextIO

from .engine import QuizSession
from .errors import ErrorCode, QuizStateError
from .models import Deck

CODES = {"cyan": "38;5;51", "magenta": "38;5;199", "lime": "38;5;48", "amber": "38;5;214",
         "red": "38;5;203", "muted": "38;5;245", "bold": "1", "reset": "0"}
KEYS = "12345678"


def colour_enabled(stream: TextIO) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(stream, "isatty") and stream.isatty()


class Console:
    def __init__(self, out: TextIO | None = None, colour: bool | None = None, width: int | None = None):
        self.out = out or sys.stdout
        self.colour = colour_enabled(self.out) if colour is None else colour
        self.width = width or min(shutil.get_terminal_size((88, 24)).columns, 100)

    def paint(self, text: str, *styles: str) -> str:
        if not self.colour or not styles:
            return text
        return "".join(f"\x1b[{CODES[s]}m" for s in styles) + text + "\x1b[0m"

    def line(self, text: str = "", *styles: str) -> None:
        self.out.write(self.paint(text, *styles) + "\n")

    def wrap(self, text: str, indent: str = "", *styles: str) -> None:
        """Word-wrap ``text``; continuation lines line up under the first line's text."""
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


#: Typed answers can be "q", so they quit with ":q" (or Ctrl-D).
TYPED_QUIT = (":q", ":quit", ":exit")
DEFAULT_SHELL = {"cisco-ios": "Router#", "bash": "$", "powershell": "PS>", "python": ">>>",
                 "csharp": ">", "javascript": ">", "sql": "SQL>"}


def _ask_typed(c: Console, session: QuizSession, q, read: Callable[[str], str]):
    """Read a typed answer for a command question; None means the player quit."""
    label = q.language.replace("cisco-ios", "Cisco IOS") if q.language else "terminal"
    c.line(f"  type your answer · {label} · Enter to run", "muted")
    shell = q.shell or DEFAULT_SHELL.get(q.language, ">")
    while True:
        try:
            raw = read(c.paint(f"{shell} ", "lime"))
        except EOFError:
            return None
        if raw.strip().lower() in TYPED_QUIT:
            return None
        try:
            return session.answer(raw)
        except QuizStateError as err:
            c.line(err.message, "red")


def _show_typed(c: Console, q, outcome) -> None:
    if outcome.correct:
        c.line("ACCESS GRANTED  correct", "bold", "lime")
    else:
        c.line("ACCESS DENIED", "bold", "red")
        label = "Pattern" if q.match == "regex" else "Accepted"
        for a in q.accept:
            c.wrap(f"{label}: {a}", "  ", "lime")
    if q.explanation:
        c.wrap(q.explanation, "  ", "muted")


def play(deck: Deck, session: QuizSession, *, console: Console | None = None,
         read: Callable[[str], str] = input) -> int:
    """Run the quiz. Returns the percentage scored (or -1 if the player quit)."""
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
        meta = " · ".join(x for x in (q.category, q.difficulty.title() if q.difficulty else "",
                                      f"select {len(q.answer)}" if q.is_multi else "") if x)
        if meta:
            c.line(meta, "muted")
        c.wrap(q.prompt, "", "bold")
        if q.code:
            c.exhibit(q.code)
        if q.is_command:
            outcome = _ask_typed(c, session, q, read)
            if outcome is None:
                c.line("Run paused. Nothing was saved.", "amber")
                return -1
            _show_typed(c, q, outcome)
            session.next()
            continue
        for i, ch in enumerate(shown):
            c.wrap(ch.text, f"  [{KEYS[i]}] ")
        while True:
            try:
                raw = read(c.paint("> ", "cyan"))
            except EOFError:
                raw = "q"
            if raw.strip().lower() in ("q", "quit", "exit"):
                c.line("Run paused. Nothing was saved.", "amber")
                return -1
            try:
                picks = parse_choice(raw, len(shown), q.is_multi)
                outcome = session.answer([shown[i].id for i in picks])
                break
            except QuizStateError as err:
                c.line(err.message, "red")
        if outcome.correct:
            c.line("ACCESS GRANTED  correct", "bold", "lime")
        else:
            right = " + ".join(q.choice(a).text for a in q.answer)
            c.line("ACCESS DENIED", "bold", "red")
            c.wrap(f"Answer: {right}", "  ", "lime")
        if q.explanation:
            c.wrap(q.explanation, "  ", "muted")
        session.next()
    r = session.results()
    c.line()
    c.rule("RUN COMPLETE")
    style = "lime" if r.percent >= 75 else "amber" if r.percent >= 50 else "red"
    c.line(f"{r.percent}%  ({r.score}/{r.total})", "bold", style)
    if len(r.by_category) > 1:
        for name, v in sorted(r.by_category.items(), key=lambda kv: kv[1]["correct"] / kv[1]["total"]):
            filled = round(v["correct"] / v["total"] * 20)
            c.line(f"  {name[:28]:<28} {c.paint('█' * filled, 'cyan')}{'░' * (20 - filled)} {v['correct']}/{v['total']}")
    return r.percent
