"""The quiz engine: a small state machine over a validated deck.

Mirrors ``web/assets/js/core/engine.js``::

    QuizSession.create(deck) -> current() -> answer() -> next() -> ... -> results()

Never mutates the deck. ``to_dict()``/``restore()`` save and resume a run.
"""
from __future__ import annotations

import random
import secrets
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable

from .errors import ErrorCode, InvalidArgumentError, MathError, QuizStateError
from .models import Choice, Deck, Question
from .schema import DIFFICULTIES

SESSION_VERSION = 1

#: Minutes an exam may last.
MAX_EXAM_MINUTES = 600
#: Exam pacing: the CCNA gives 120 minutes for about 100 questions.
EXAM_SECONDS_PER_QUESTION = 72


def exam_pace(count: int) -> int:
    """The usual number of minutes for an exam of ``count`` questions."""
    return min(MAX_EXAM_MINUTES, max(1, -(-count * EXAM_SECONDS_PER_QUESTION // 60)))


@dataclass(frozen=True)
class MockPlan:
    """What a mock exam of a deck looks like."""
    questions: int
    minutes: int
    #: questions from each domain
    shares: dict[str, int]


def _shares(domains: tuple[tuple[str, int], ...], count: int) -> dict[str, int]:
    """Share ``count`` questions out by weight. What is left over goes to the largest remainders."""
    total = sum(w for _, w in domains)
    shares = {c: w * count // total for c, w in domains}
    by_rest = sorted(range(len(domains)), key=lambda i: (-(domains[i][1] * count % total), i))
    for i in by_rest[: count - sum(shares.values())]:
        shares[domains[i][0]] += 1
    return shares


def mock_plan(deck: Deck) -> MockPlan | None:
    """The largest mock exam the deck has questions for with every domain at its real share, or None without ``exam``.

    The clock runs at the pace of the real exam, or :func:`exam_pace` when that has none.
    """
    if deck.exam is None:
        return None
    have = Counter(q.category for q in deck.questions)
    for count in range(min(deck.exam.questions, len(deck)), 0, -1):
        shares = _shares(deck.exam.domains, count)
        if all(n <= have[c] for c, n in shares.items()):
            break
    real = deck.exam.minutes
    return MockPlan(count, -(-count * real // deck.exam.questions) if real else exam_pace(count), shares)


def _valid_minutes(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 < value <= MAX_EXAM_MINUTES


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _seconds_at(stamp: Any) -> float | None:
    """Seconds since 1970 for an ISO time (Python 3.10 reads no trailing ``Z``), or None."""
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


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
    #: (question, chosen choices, typed text) for every miss. The text is "" for choice questions,
    #: and "SSH → 22; DNS → 80" for a matching question
    missed: list[tuple[Question, tuple[Choice, ...], str]] = field(default_factory=list)
    #: ids of the questions whose time ran out (they are also in ``missed``)
    timed_out: list[str] = field(default_factory=list)
    #: ids of the questions an exam ended without an answer to (they are also in ``missed``)
    unanswered: list[str] = field(default_factory=list)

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
               timed: bool = True, lessons: bool = True, exam_minutes: int | None = None,
               mock: bool = False) -> "QuizSession":
        """Start a run. ``timed=False`` ignores every ``timeLimit``; ``lessons=False`` skips briefings.

        ``exam_minutes`` makes the run an exam: one clock for the whole run, which starts
        now and never pauses. Question timers and lessons are off.

        ``mock=True`` makes it a mock of the deck's real ``exam``: :func:`mock_plan` says how many
        questions come from each domain and, without ``exam_minutes``, how long it lasts.
        """
        if not isinstance(deck, Deck):
            raise InvalidArgumentError("QuizSession.create needs a Deck.")
        if difficulty and difficulty not in DIFFICULTIES:
            raise InvalidArgumentError(f'Unknown difficulty "{difficulty}".')
        if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0):
            raise InvalidArgumentError("Question limit must be a positive whole number.")
        if exam_minutes is not None and not _valid_minutes(exam_minutes):
            raise InvalidArgumentError(f"Exam minutes must be a whole number from 1 to {MAX_EXAM_MINUTES}.")
        plan = None
        if mock:
            plan = mock_plan(deck)
            if plan is None:
                raise InvalidArgumentError(f'The deck "{deck.id}" has no mock exam.', hint='Decks with an "exam" have one.')
            if limit or difficulty or category or question_ids is not None:
                raise InvalidArgumentError("A mock exam picks its own questions.",
                                           hint="Leave out the limit, difficulty and category.")
            exam_minutes = plan.minutes if exam_minutes is None else exam_minutes
        exam = exam_minutes is not None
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
        if plan:
            picked = {q.id for name, n in plan.shares.items() for q in rng.sample([q for q in pool if q.category == name], n)}
            pool = [q for q in pool if q.id in picked]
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
            if deck.question(qid).is_ordering:
                # Always mixed up, also when nothing else is, and never right from the start.
                if not shuffle_choices:
                    rng.shuffle(ids)
                if tuple(ids) == deck.question(qid).answer:
                    ids.append(ids.pop(0))
            choice_order[qid] = ids
        return cls(deck, {
            "version": SESSION_VERSION, "deckId": deck.id, "seed": seed, "order": order,
            "choiceOrder": choice_order, "index": 0, "responses": [], "startedAt": _now(), "finishedAt": None,
            "settings": {"timed": bool(timed) and not exam, "lessons": bool(lessons) and not exam,
                         "examMinutes": exam_minutes, "mock": bool(mock)},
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
                    isinstance(r.get("choiceIds"), list) or isinstance(r.get("input"), str) or isinstance(r.get("pairs"), dict)):
                fail("answers are out of order")
        if not index <= len(responses) <= index + 1:
            fail("answers are out of step")
        minutes = (saved.get("settings") or {}).get("examMinutes")
        if minutes is not None and not (_valid_minutes(minutes) and _seconds_at(saved.get("startedAt")) is not None):
            fail("its exam clock is invalid")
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

    @property
    def exam_minutes(self) -> int | None:
        """Length of the exam in minutes, or None for a practice run."""
        return (self.state.get("settings") or {}).get("examMinutes")

    @property
    def exam_ends_at(self) -> float | None:
        """When the exam clock runs out (seconds since 1970, like ``time.time()``), or None for a practice run."""
        started = _seconds_at(self.state.get("startedAt"))
        return None if self.exam_minutes is None or started is None else started + self.exam_minutes * 60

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

    def answer(self, picked: str | Iterable[str] | dict[str, str], *, elapsed: float | None = None) -> Outcome:
        """Choice id(s) for choice questions, all of them in order for ordering questions, ``{choice id: option}``
        for matching questions and the typed text for command questions.

        ``elapsed`` is how many seconds the player took, kept with the answer. On a timed question an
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
            if q.is_math:
                self._check_math(q, picked, late)
            correct = q.is_correct(picked) and not late
            self.state["responses"].append(self._record({"questionId": q.id, "input": picked, "correct": correct}, late,
                                                         elapsed))
            return Outcome(correct, (picked,), q.accept, q.explanation, late)

        def invalid(why: str, hint: str = "Pick a choice first.") -> QuizStateError:
            return QuizStateError(why, code=ErrorCode.QUIZ_ANSWER_INVALID, hint=hint)
        if q.is_matching:
            if not isinstance(picked, dict) or set(picked) != {c.id for c in q.choices}:
                raise invalid("Every choice needs a match.", "Pick an option for each one.")
            for option in picked.values():
                if option not in q.options:
                    raise invalid(f'"{option}" is not an option for this question.')
            late = self._late(q, elapsed)
            correct = q.is_correct(picked) and not late
            pairs = {c.id: picked[c.id] for c in q.choices}
            self.state["responses"].append(self._record({"questionId": q.id, "pairs": pairs, "correct": correct}, late,
                                                         elapsed))
            return Outcome(correct, tuple(pairs.values()), tuple(c.pair for c in q.choices), q.explanation, late)
        chosen = [picked] if isinstance(picked, str) else list(dict.fromkeys(picked))
        if not chosen:
            raise invalid("No choice was selected.")
        if q.is_ordering and len(chosen) != len(q.choices):
            raise invalid("Put every choice in order.", "Name each one once.")
        if not q.is_multi and not q.is_ordering and len(chosen) > 1:
            raise invalid("Only one choice can be selected.")
        for cid in chosen:
            if cid not in {c.id for c in q.choices}:
                raise invalid(f'"{cid}" is not a choice for this question.')
        ordered = tuple(chosen) if q.is_ordering else tuple(c.id for c in shown if c.id in chosen)
        late = self._late(q, elapsed)
        correct = q.is_correct(chosen) and not late
        self.state["responses"].append(self._record({"questionId": q.id, "choiceIds": list(ordered),
                                                     "correct": correct}, late, elapsed))
        return Outcome(correct, ordered, q.answer, q.explanation, late)

    def _check_math(self, q: Question, typed: str, late: bool) -> None:
        """Send an answer back that can't be read as math, or that is right but not yet in the form asked for.
        An exam only does the first, because the second would mark the answer."""
        from .matching import FORM_NOTES, judge
        try:
            found = judge(typed, q.accept, q.form, q.tolerance)
        except MathError as err:
            raise QuizStateError(err.message, code=ErrorCode.QUIZ_ANSWER_INVALID, hint=err.hint or "Check how it is written.") from err
        if found == "form" and not late and self.exam_minutes is None:
            raise QuizStateError(FORM_NOTES[q.form], code=ErrorCode.QUIZ_ANSWER_INVALID, hint="Keep going from there.")

    def timeout(self) -> Outcome:
        """The clock ran out before an answer: record the current question as timed out (wrong)."""
        if self.is_complete:
            raise QuizStateError("Cannot time out: the quiz is complete.")
        if self.is_answered:
            raise QuizStateError("This question has already been answered.")
        _, q, _ = self.current()
        record: dict[str, Any] = {"questionId": q.id}
        record.update(self._blank(q))
        record.update(correct=False)
        self.state["responses"].append(self._record(record, True, self.time_limit(q)))
        right = q.accept if q.is_command else tuple(c.pair for c in q.choices) if q.is_matching else q.answer
        return Outcome(False, (), right, q.explanation, True)

    @staticmethod
    def _blank(q: Question) -> dict[str, Any]:
        """The answer of a question nobody answered."""
        return {"input": ""} if q.is_command else {"pairs": {}} if q.is_matching else {"choiceIds": []}

    def _late(self, q: Question, elapsed: float | None) -> bool:
        limit = self.time_limit(q)
        if elapsed is not None and (not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool) or elapsed < 0):
            raise InvalidArgumentError("elapsed must be a number of seconds, 0 or more.")
        return bool(limit and elapsed is not None and elapsed > limit)

    @staticmethod
    def _record(record: dict[str, Any], late: bool, elapsed: float | None) -> dict[str, Any]:
        if late:
            record["timedOut"] = True
        if elapsed is not None:
            record["seconds"] = round(elapsed, 1)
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

    def finish(self) -> None:
        """End the run now. Every question without an answer counts as wrong and is marked ``unanswered``.

        For an exam whose clock ran out, or one handed in early.
        """
        if self.is_complete:
            raise QuizStateError("The quiz is already complete.")
        for qid in self.state["order"][len(self.state["responses"]):]:
            self.state["responses"].append({"questionId": qid, **self._blank(self.deck.question(qid)), "correct": False, "unanswered": True})
        self.state["index"] = self.total
        now = datetime.now(timezone.utc).timestamp()
        end = now if self.exam_ends_at is None else min(now, self.exam_ends_at)
        self.state["finishedAt"] = datetime.fromtimestamp(end, timezone.utc).isoformat()

    def results(self) -> Results:
        if not self.is_complete:
            raise QuizStateError("Results are only available once the quiz is complete.")
        by_cat: dict[str, dict[str, int]] = {}
        by_diff: dict[str, dict[str, int]] = {}
        missed = []
        timed_out = []
        unanswered = []
        for r in self.state["responses"]:
            q = self.deck.question(r["questionId"])
            for bucket, key in ((by_cat, q.category or "General"), (by_diff, q.difficulty or "unrated")):
                b = bucket.setdefault(key, {"correct": 0, "total": 0})
                b["total"] += 1
                b["correct"] += int(r["correct"])
            if not r["correct"]:
                missed.append((q, tuple(q.choice(c) for c in r.get("choiceIds", [])),
                               r.get("input", q.pairs_text(r.get("pairs", {})))))
            if r.get("timedOut"):
                timed_out.append(q.id)
            if r.get("unanswered"):
                unanswered.append(q.id)
        return Results(self.deck.id, self.deck.title, self.score, self.total, by_cat, by_diff, missed, timed_out,
                       unanswered)

    def to_dict(self) -> dict[str, Any]:
        import copy
        return copy.deepcopy(self.state)
