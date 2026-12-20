"""Typed, immutable views of validated decks.

Build them with :meth:`Deck.from_dict` (which validates) and turn them back
into JSON-ready dicts with :meth:`Deck.to_dict`. The dict form is the
interchange format; these classes are for convenient, safe Python code.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterator

from .schema import DECK_SCHEMA, validate_deck


@dataclass(frozen=True)
class Choice:
    id: str
    text: str


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    prompt: str
    choices: tuple[Choice, ...] = ()
    answer: tuple[str, ...] = ()  # choice ids; one unless type == "multi-select"; empty for "command"
    code: str = ""
    category: str = ""
    difficulty: str = ""
    explanation: str = ""
    # typed-answer ("command") questions only
    shell: str = ""
    accept: tuple[str, ...] = ()
    match: str = "command"
    case_sensitive: bool | None = None  # None = the match mode's default
    language: str = ""
    # any question type
    lesson: str = ""  # briefing shown before the question
    time_limit: int | None = None  # seconds; None = untimed

    @property
    def is_command(self) -> bool:
        return self.type == "command"

    @property
    def is_multi(self) -> bool:
        return self.type == "multi-select"

    @property
    def correct_choices(self) -> tuple[Choice, ...]:
        return tuple(c for c in self.choices if c.id in self.answer)

    def choice(self, choice_id: str) -> Choice:
        for c in self.choices:
            if c.id == choice_id:
                return c
        raise KeyError(choice_id)

    def is_correct(self, picked: str | list[str] | tuple[str, ...] | set[str]) -> bool:
        """Choice ids for choice questions; the typed text for command questions."""
        if self.is_command:
            from .matching import is_match
            return isinstance(picked, str) and is_match(picked, self.accept, self.match, self.case_sensitive)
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
            if self.case_sensitive is not None:
                out["caseSensitive"] = self.case_sensitive
            if self.language:
                out["language"] = self.language
        else:
            out["choices"] = [{"id": c.id, "text": c.text} for c in self.choices]
            out["answer"] = list(self.answer) if self.is_multi else self.answer[0]
        for key in ("code", "category", "difficulty"):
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
                      category=q.get("category", ""), difficulty=q.get("difficulty", ""),
                      explanation=q.get("explanation", ""), lesson=q.get("lesson", ""),
                      time_limit=q.get("timeLimit"))
        if q["type"] == "command":
            return cls(**common, shell=q.get("shell", ""), accept=tuple(q["accept"]),
                       match=q.get("match", "command"), case_sensitive=q.get("caseSensitive"),
                       language=q.get("language", ""))
        answer = q["answer"]
        return cls(**common, choices=tuple(Choice(c["id"], c["text"]) for c in q["choices"]),
                   answer=tuple(answer) if isinstance(answer, list) else (answer,))


@dataclass(frozen=True)
class Deck:
    id: str
    title: str
    questions: tuple[Question, ...]
    description: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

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
        out["questions"] = [q.to_dict() for q in self.questions]
        return out

    @classmethod
    def from_dict(cls, raw: object, *, source: str = "deck") -> "Deck":
        """Validate ``raw`` and build a Deck. Raises DeckValidationError."""
        d = validate_deck(raw, source=source)
        return cls(
            id=d["id"], title=d["title"], description=d.get("description", ""),
            tags=tuple(d.get("tags", ())),
            questions=tuple(Question._from_valid(q) for q in d["questions"]),
        )
