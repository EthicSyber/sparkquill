"""Typed, immutable views of validated decks.

Build them with :meth:`Deck.from_dict` (which validates) and turn them back
into JSON-ready dicts with :meth:`Deck.to_dict`. The dict form is the
interchange format; these classes are for convenient, safe Python code.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator

from .schema import DECK_SCHEMA, validate_deck


def sort_options(options: Iterable[str]) -> list[str]:
    """Numbers by value first, then text by letter. Mirrored in ``web/assets/js/core/schema.js``."""
    return sorted(options, key=lambda o: (0, int(o), o) if re.fullmatch("[0-9]{1,15}", o) else (1, 0, o.lower(), o))


@dataclass(frozen=True)
class Choice:
    id: str
    text: str
    pair: str = ""  # matching questions: what this choice goes with


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    prompt: str
    choices: tuple[Choice, ...] = ()
    answer: tuple[str, ...] = ()  # choice ids (ordering: all, in order); empty for "command" and "matching"
    code: str = ""
    category: str = ""
    difficulty: str = ""
    explanation: str = ""
    # typed-answer ("command") questions only
    shell: str = ""
    accept: tuple[str, ...] = ()
    match: str = "command"
    form: str = "any"  # match "math": how the answer has to be written
    tolerance: float = 0  # match "math": how far off a number may be
    case_sensitive: bool | None = None  # None = the match mode's default
    language: str = ""
    multiline: bool = False
    example: str = ""  # a readable accepted answer, for regex questions
    # matching questions only
    decoys: tuple[str, ...] = ()  # options that belong to no choice
    # any question type
    lesson: str = ""  # briefing shown before the question
    image: str = ""  # a file in decks/images
    image_alt: str = ""  # the same picture in words
    graph: str = ""  # a graph or shape as lines of text, see sparkquill.mathkit.graph
    time_limit: int | None = None  # seconds; None = untimed

    @property
    def is_command(self) -> bool:
        return self.type == "command"

    @property
    def is_math(self) -> bool:
        """A typed answer that is read as math."""
        return self.is_command and self.match == "math"

    @property
    def graph_alt(self) -> str:
        """The graph in words."""
        from .mathkit.graph import parse_graph
        return parse_graph(self.graph)["alt"] if self.graph else ""

    @property
    def is_multi(self) -> bool:
        return self.type == "multi-select"

    @property
    def is_ordering(self) -> bool:
        return self.type == "ordering"

    @property
    def is_matching(self) -> bool:
        return self.type == "matching"

    @property
    def options(self) -> tuple[str, ...]:
        """What the choices of a matching question can be paired with, sorted so the order gives nothing away."""
        return tuple(sort_options({c.pair for c in self.choices if c.pair} | set(self.decoys)))

    @property
    def right_text(self) -> str:
        """The right answer as one line of text (a regex question shows its example when it has one)."""
        if self.is_command:
            return self.example or (self.accept[0] if self.is_math else " | ".join(self.accept))
        if self.is_matching:
            return self.pairs_text({c.id: c.pair for c in self.choices})
        return (" → " if self.is_ordering else " + ").join(self.choice(a).text for a in self.answer)

    def pairs_text(self, pairs: dict[str, str]) -> str:
        return "; ".join(f"{c.text} → {pairs[c.id]}" for c in self.choices if c.id in pairs)

    @property
    def correct_choices(self) -> tuple[Choice, ...]:
        return tuple(c for c in self.choices if c.id in self.answer)

    def choice(self, choice_id: str) -> Choice:
        for c in self.choices:
            if c.id == choice_id:
                return c
        raise KeyError(choice_id)

    def is_correct(self, picked: str | list[str] | tuple[str, ...] | set[str] | dict[str, str]) -> bool:
        """Choice ids for choice questions (in order for ordering), the typed text for command questions,
        and ``{choice id: option}`` for matching questions."""
        if self.is_command:
            from .matching import is_match, is_math_match
            if self.is_math:
                return isinstance(picked, str) and is_math_match(picked, self.accept, self.form, self.tolerance)
            return isinstance(picked, str) and is_match(picked, self.accept, self.match, self.case_sensitive,
                                                         multiline=self.multiline, language=self.language)
        if self.is_matching:
            return isinstance(picked, dict) and picked == {c.id: c.pair for c in self.choices}
        if self.is_ordering:
            return tuple(picked) == self.answer
        chosen = {picked} if isinstance(picked, str) else set(picked)
        return chosen == set(self.answer)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"id": self.id, "type": self.type}
        if self.lesson:
            out["lesson"] = self.lesson
        out["prompt"] = self.prompt
        if self.is_command:
            if self.shell:
                out["shell"] = self.shell
            out["accept"] = list(self.accept)
            if self.match != "command":
                out["match"] = self.match
            if self.form != "any":
                out["form"] = self.form
            if self.tolerance:
                out["tolerance"] = self.tolerance
            if self.case_sensitive is not None:
                out["caseSensitive"] = self.case_sensitive
            if self.language:
                out["language"] = self.language
            if self.multiline:
                out["multiline"] = True
            if self.example:
                out["example"] = self.example
        else:
            out["choices"] = [{"id": c.id, "text": c.text, **({"pair": c.pair} if self.is_matching else {})}
                              for c in self.choices]
            if self.decoys:
                out["decoys"] = list(self.decoys)
            if not self.is_matching:
                out["answer"] = list(self.answer) if self.is_multi or self.is_ordering else self.answer[0]
        if self.code:
            out["code"] = self.code
        if self.image:
            out["image"] = {"file": self.image, "alt": self.image_alt}
        if self.graph:
            out["graph"] = self.graph
        for key in ("category", "difficulty"):
            if getattr(self, key):
                out[key] = getattr(self, key)
        if self.time_limit:
            out["timeLimit"] = self.time_limit
        if self.explanation:
            out["explanation"] = self.explanation
        return out

    @classmethod
    def _from_valid(cls, q: dict[str, Any]) -> "Question":
        common = dict(id=q["id"], type=q["type"], prompt=q["prompt"], code=q.get("code", ""),
                      image=q.get("image", {}).get("file", ""), image_alt=q.get("image", {}).get("alt", ""), graph=q.get("graph", ""),
                      category=q.get("category", ""), difficulty=q.get("difficulty", ""),
                      explanation=q.get("explanation", ""), lesson=q.get("lesson", ""),
                      time_limit=q.get("timeLimit"))
        if q["type"] == "command":
            return cls(**common, shell=q.get("shell", ""), accept=tuple(q["accept"]),
                       match=q.get("match", "command"), form=q.get("form", "any"), tolerance=q.get("tolerance", 0), case_sensitive=q.get("caseSensitive"),
                       language=q.get("language", ""), multiline=q.get("multiline", False),
                       example=q.get("example", ""))
        answer = q.get("answer", [])
        return cls(**common, choices=tuple(Choice(c["id"], c["text"], c.get("pair", "")) for c in q["choices"]),
                   decoys=tuple(q.get("decoys", ())),
                   answer=tuple(answer) if isinstance(answer, list) else (answer,))


@dataclass(frozen=True)
class Exam:
    """The real exam a deck prepares for: its size, its length and the share of each domain."""
    questions: int
    domains: tuple[tuple[str, int], ...]  # (category, percent)
    minutes: int | None = None  # None: no clock that a mock exam could copy

    def to_dict(self) -> dict[str, Any]:
        return {"questions": self.questions, **({"minutes": self.minutes} if self.minutes else {}),
                "domains": [{"category": c, "weight": w} for c, w in self.domains]}


@dataclass(frozen=True)
class Deck:
    id: str
    title: str
    questions: tuple[Question, ...]
    description: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)
    exam: Exam | None = None

    def __len__(self) -> int:
        return len(self.questions)

    def __iter__(self) -> Iterator[Question]:
        return iter(self.questions)

    def question(self, question_id: str) -> Question:
        for q in self.questions:
            if q.id == question_id:
                return q
        raise KeyError(question_id)

    @property
    def categories(self) -> list[str]:
        return sorted({q.category for q in self.questions if q.category}, key=str.lower)

    @property
    def difficulties(self) -> list[str]:
        from .schema import DIFFICULTIES
        present = {q.difficulty for q in self.questions}
        return [d for d in DIFFICULTIES if d in present]

    def stats(self) -> dict[str, Any]:
        """Counts by type, difficulty and category."""
        return {
            "questions": len(self.questions),
            "types": dict(Counter(q.type for q in self.questions)),
            "difficulties": dict(Counter(q.difficulty or "unrated" for q in self.questions)),
            "categories": dict(Counter(q.category or "General" for q in self.questions).most_common()),
            "with_exhibit": sum(1 for q in self.questions if q.code),
            "with_picture": sum(1 for q in self.questions if q.image),
            "with_explanation": sum(1 for q in self.questions if q.explanation),
            "with_lesson": sum(1 for q in self.questions if q.lesson),
            "timed": sum(1 for q in self.questions if q.time_limit),
        }

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"schema": DECK_SCHEMA, "id": self.id, "title": self.title}
        if self.description:
            out["description"] = self.description
        if self.tags:
            out["tags"] = list(self.tags)
        if self.exam:
            out["exam"] = self.exam.to_dict()
        out["questions"] = [q.to_dict() for q in self.questions]
        return out

    @classmethod
    def from_dict(cls, raw: object, *, source: str = "deck") -> "Deck":
        """Validate ``raw`` and build a Deck. Raises DeckValidationError."""
        d = validate_deck(raw, source=source)
        exam = d.get("exam")
        return cls(
            id=d["id"], title=d["title"], description=d.get("description", ""),
            tags=tuple(d.get("tags", ())),
            exam=exam and Exam(exam["questions"], tuple((x["category"], x["weight"]) for x in exam["domains"]),
                               exam.get("minutes")),
            questions=tuple(Question._from_valid(q) for q in d["questions"]),
        )
