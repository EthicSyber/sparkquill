"""The quiz engine: a small state machine over a validated deck.

Mirrors ``web/assets/js/core/engine.js``::

    QuizSession.create(deck) -> current() -> answer() -> next() -> ... -> results()

Never mutates the deck. ``to_dict()``/``restore()`` save and resume a run.
"""
from __future__ import annotations

import random
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable

from .errors import ErrorCode, InvalidArgumentError, QuizStateError
from .models import Choice, Deck, Question
from .schema import DIFFICULTIES

SESSION_VERSION = 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Outcome:
    correct: bool
    picked: tuple[str, ...]
    answer: tuple[str, ...]
    explanation: str
    #: answered after the question's time limit (or the clock ran out); always counts as wrong
    timed_out: bool = False


@dataclass
class Results:
    deck_id: str
    deck_title: str
    score: int
    total: int
    by_category: dict[str, dict[str, int]]
    by_difficulty: dict[str, dict[str, int]]
    #: (question, chosen choices, typed text) for every miss; typed text is "" for choice questions
    missed: list[tuple[Question, tuple[Choice, ...], str]] = field(default_factory=list)
    #: ids of the questions whose time ran out (they are also in ``missed``)
    timed_out: list[str] = field(default_factory=list)

    @property
    def percent(self) -> int:
        return round(self.score / self.total * 100) if self.total else 0


class QuizSession:
    def __init__(self, deck: Deck, state: dict[str, Any]):
        self.deck = deck
        self.state = state

    @classmethod
    def create(cls, deck: Deck, *, shuffle_questions: bool = True, shuffle_choices: bool = True,
               limit: int | None = None, difficulty: str | None = None, category: str | None = None,
               question_ids: Iterable[str] | None = None, seed: int | None = None,
               timed: bool = True, lessons: bool = True) -> "QuizSession":
        """Start a run. ``timed=False`` ignores every ``timeLimit``; ``lessons=False`` skips briefings."""
        if not isinstance(deck, Deck):
            raise InvalidArgumentError("QuizSession.create needs a Deck.")
        if difficulty and difficulty not in DIFFICULTIES:
            raise InvalidArgumentError(f'Unknown difficulty "{difficulty}".')
        if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0):
            raise InvalidArgumentError("Question limit must be a positive whole number.")
        pool = list(deck.questions)
        if difficulty:
            pool = [q for q in pool if q.difficulty == difficulty]
        if category:
            pool = [q for q in pool if q.category == category]
        if question_ids is not None:
            wanted = set(question_ids)
            pool = [q for q in pool if q.id in wanted]
        if not pool:
            raise QuizStateError("No questions match those settings.", code=ErrorCode.QUIZ_EMPTY,
                                 hint="Try a different difficulty or category.")
        seed = secrets.randbits(32) if seed is None else seed
        rng = random.Random(seed)
        order = [q.id for q in pool]
        if shuffle_questions:
            rng.shuffle(order)
        if limit:
            order = order[:limit]
        choice_order = {}
        for qid in order:
            ids = [c.id for c in deck.question(qid).choices]
            if shuffle_choices and deck.question(qid).type != "true-false":
                rng.shuffle(ids)
            choice_order[qid] = ids
        return cls(deck, {
            "version": SESSION_VERSION, "deckId": deck.id, "seed": seed, "order": order,
            "choiceOrder": choice_order, "index": 0, "responses": [], "startedAt": _now(), "finishedAt": None,
            "settings": {"timed": bool(timed), "lessons": bool(lessons)},
        })

    @classmethod
    def restore(cls, deck: Deck, saved: Any) -> "QuizSession":
        def fail(why: str) -> None:
            raise QuizStateError(f"Saved quiz cannot be resumed: {why}.", hint="Start a new quiz instead.")
        if not isinstance(saved, dict):
            fail("no saved data")
        if saved.get("version") != SESSION_VERSION:
            fail("it was saved by a different SparkQuill version")
        if saved.get("deckId") != deck.id:
            fail("it belongs to another deck")
        order = saved.get("order")
        if not isinstance(order, list) or not order:
            fail("question order is missing")
        ids = {q.id for q in deck.questions}
        for qid in order:
            if qid not in ids:
                fail("the deck has changed")
            co = (saved.get("choiceOrder") or {}).get(qid)
            if not isinstance(co, list) or sorted(co) != sorted(c.id for c in deck.question(qid).choices):
                fail("the deck has changed")
        index = saved.get("index")
        responses = saved.get("responses")
        if not isinstance(index, int) or not 0 <= index <= len(order):
            fail("position is invalid")
        if not isinstance(responses, list) or len(responses) > len(order):
            fail("answers are invalid")
        for i, r in enumerate(responses):
            if not isinstance(r, dict) or r.get("questionId") != order[i] or not (
                    isinstance(r.get("choiceIds"), list) or isinstance(r.get("input"), str)):
                fail("answers are out of order")
        if not index <= len(responses) <= index + 1:
            fail("answers are out of step")
        import copy
        return cls(deck, copy.deepcopy(saved))

    # -- state ---------------------------------------------------------------
    @property
    def total(self) -> int:
        return len(self.state["order"])

    @property
    def index(self) -> int:
        return self.state["index"]

    @property
    def is_complete(self) -> bool:
        return self.index >= self.total

    @property
    def is_answered(self) -> bool:
        return len(self.state["responses"]) > self.index

    @property
    def timed(self) -> bool:
        """False when the run was started with timers off."""
        return (self.state.get("settings") or {}).get("timed", True) is not False

    @property
    def lessons(self) -> bool:
        """False when the run was started with lessons off."""
        return (self.state.get("settings") or {}).get("lessons", True) is not False

    def time_limit(self, question: Question) -> int | None:
        """Seconds allowed for ``question`` in this run, or None when untimed."""
        return question.time_limit if self.timed and question.time_limit else None

    @property
    def score(self) -> int:
        return sum(1 for r in self.state["responses"] if r["correct"])

    def current(self) -> tuple[int, Question, tuple[Choice, ...]]:
        """``(number, question, choices in display order)``."""
        if self.is_complete:
            raise QuizStateError("The quiz is already complete.")
        qid = self.state["order"][self.index]
        q = self.deck.question(qid)
        return self.index + 1, q, tuple(q.choice(cid) for cid in self.state["choiceOrder"][qid])

    def answer(self, picked: str | Iterable[str], *, elapsed: float | None = None) -> Outcome:
        """Choice id(s) for choice questions; the typed text for command questions.

        ``elapsed`` is how many seconds the player took. On a timed question an
        answer that took longer than the limit is recorded, but counts as wrong.
        """
        if self.is_complete:
            raise QuizStateError("Cannot answer: the quiz is complete.")
        if self.is_answered:
            raise QuizStateError("This question has already been answered.")
        _, q, shown = self.current()
        if q.is_command:
            from .matching import MAX_INPUT, trim
            if not isinstance(picked, str) or not trim(picked):
                raise QuizStateError("Type an answer first.", code=ErrorCode.QUIZ_ANSWER_INVALID,
                                     hint="Type a command or a line of code.")
            if len(picked) > MAX_INPUT:
                raise QuizStateError("That answer is too long.", code=ErrorCode.QUIZ_ANSWER_INVALID,
                                     hint=f"Keep it under {MAX_INPUT} characters.")
            late = self._late(q, elapsed)
            correct = q.is_correct(picked) and not late
            self.state["responses"].append(self._record({"questionId": q.id, "input": picked, "correct": correct}, late))
            return Outcome(correct, (picked,), q.accept, q.explanation, late)
        chosen = [picked] if isinstance(picked, str) else list(dict.fromkeys(picked))

        def invalid(why: str) -> QuizStateError:
            return QuizStateError(why, code=ErrorCode.QUIZ_ANSWER_INVALID, hint="Pick a choice first.")
        if not chosen:
            raise invalid("No choice was selected.")
        if not q.is_multi and len(chosen) > 1:
            raise invalid("Only one choice can be selected.")
        for cid in chosen:
            if cid not in {c.id for c in q.choices}:
                raise invalid(f'"{cid}" is not a choice for this question.')
        ordered = tuple(c.id for c in shown if c.id in chosen)
        late = self._late(q, elapsed)
        correct = q.is_correct(chosen) and not late
        self.state["responses"].append(self._record({"questionId": q.id, "choiceIds": list(ordered),
                                                     "correct": correct}, late))
        return Outcome(correct, ordered, q.answer, q.explanation, late)

    def timeout(self) -> Outcome:
        """The clock ran out before an answer: record the current question as timed out (wrong)."""
        if self.is_complete:
            raise QuizStateError("Cannot time out: the quiz is complete.")
        if self.is_answered:
            raise QuizStateError("This question has already been answered.")
        _, q, _ = self.current()
        record: dict[str, Any] = {"questionId": q.id}
        record.update({"input": ""} if q.is_command else {"choiceIds": []})
        record.update(correct=False, timedOut=True)
        self.state["responses"].append(record)
        return Outcome(False, (), q.accept if q.is_command else q.answer, q.explanation, True)

    def _late(self, q: Question, elapsed: float | None) -> bool:
        limit = self.time_limit(q)
        if elapsed is not None and (not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool) or elapsed < 0):
            raise InvalidArgumentError("elapsed must be a number of seconds, 0 or more.")
        return bool(limit and elapsed is not None and elapsed > limit)

    @staticmethod
    def _record(record: dict[str, Any], late: bool) -> dict[str, Any]:
        if late:
            record["timedOut"] = True
        return record

    def next(self) -> bool:
        if self.is_complete:
            raise QuizStateError("The quiz is already complete.")
        if not self.is_answered:
            raise QuizStateError("Answer the current question before moving on.")
        self.state["index"] += 1
        if self.is_complete:
            self.state["finishedAt"] = _now()
            return False
        return True

    def results(self) -> Results:
        if not self.is_complete:
            raise QuizStateError("Results are only available once the quiz is complete.")
        by_cat: dict[str, dict[str, int]] = {}
        by_diff: dict[str, dict[str, int]] = {}
        missed = []
        timed_out = []
        for r in self.state["responses"]:
            q = self.deck.question(r["questionId"])
            for bucket, key in ((by_cat, q.category or "General"), (by_diff, q.difficulty or "unrated")):
                b = bucket.setdefault(key, {"correct": 0, "total": 0})
                b["total"] += 1
                b["correct"] += int(r["correct"])
            if not r["correct"]:
                missed.append((q, tuple(q.choice(c) for c in r.get("choiceIds", [])), r.get("input", "")))
            if r.get("timedOut"):
                timed_out.append(q.id)
        return Results(self.deck.id, self.deck.title, self.score, self.total, by_cat, by_diff, missed, timed_out)

    def to_dict(self) -> dict[str, Any]:
        import copy
        return copy.deepcopy(self.state)
