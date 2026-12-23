import pytest

from sparkquill import QuizSession
from sparkquill.engine import MAX_EXAM_MINUTES, exam_pace
from sparkquill.errors import ErrorCode, InvalidArgumentError, QuizStateError


def play(session, right=True):
    while not session.is_complete:
        _, q, shown = session.current()
        pick = list(q.answer) if right else [next(c.id for c in shown if c.id not in q.answer)]
        session.answer(pick)
        session.next()
    return session.results()


def test_perfect_and_failed_runs(deck):
    r = play(QuizSession.create(deck, seed=1))
    assert (r.score, r.total, r.percent, r.missed) == (3, 3, 100, [])
    r = play(QuizSession.create(deck, seed=2), right=False)
    assert r.score == 0 and len(r.missed) == 3
    assert set(r.by_category) == {"Routing", "Routing Table", "General"}


def test_state_machine_refuses_misuse(deck):
    s = QuizSession.create(deck, seed=3)
    with pytest.raises(QuizStateError):
        s.next()
    with pytest.raises(QuizStateError):
        s.results()
    with pytest.raises(QuizStateError) as info:
        s.answer("nope")
    assert info.value.code is ErrorCode.QUIZ_ANSWER_INVALID
    with pytest.raises(QuizStateError):
        s.answer([])
    _, q, shown = s.current()
    s.answer(shown[0].id)
    with pytest.raises(QuizStateError):
        s.answer(shown[0].id)


def test_filters_limits_and_empty_pool(deck):
    assert QuizSession.create(deck, limit=2).total == 2
    assert QuizSession.create(deck, difficulty="expert").total == 1
    assert QuizSession.create(deck, question_ids=["q3"]).total == 1
    with pytest.raises(QuizStateError) as info:
        QuizSession.create(deck, category="Nope")
    assert info.value.code is ErrorCode.QUIZ_EMPTY
    for bad in ({"difficulty": "godlike"}, {"limit": 0}, {"limit": True}):
        with pytest.raises(InvalidArgumentError):
            QuizSession.create(deck, **bad)


def test_seeded_and_true_false_order(deck):
    a = QuizSession.create(deck, seed=9).to_dict()
    b = QuizSession.create(deck, seed=9).to_dict()
    assert a["order"] == b["order"] and a["choiceOrder"] == b["choiceOrder"]
    for seed in range(20):
        s = QuizSession.create(deck, question_ids=["q2"], seed=seed)
        assert [c.text for c in s.current()[2]] == ["True", "False"]


def test_multi_select_must_match_exactly(deck):
    s = QuizSession.create(deck, question_ids=["q3"])
    assert not s.answer(["A"]).correct
    s = QuizSession.create(deck, question_ids=["q1"])
    with pytest.raises(QuizStateError):
        s.answer(["A", "B"])


def test_save_restore_and_tamper(deck):
    s = QuizSession.create(deck, seed=5)
    s.answer(s.current()[2][0].id)
    r = QuizSession.restore(deck, s.to_dict())
    assert r.is_answered and r.score == s.score
    saved = s.to_dict()
    for broken in ({**saved, "version": 0}, {**saved, "index": 99}, {**saved, "deckId": "x"},
                   {**saved, "order": ["q1", "zzz"]}, None):
        with pytest.raises(QuizStateError):
            QuizSession.restore(deck, broken)


# --- lessons and timers -------------------------------------------------------

def _timed_deck():
    from sparkquill import Deck
    return Deck.from_dict({"schema": "sparkquill.deck/1", "id": "timed", "title": "Timed", "questions": [
        {"id": "t1", "type": "command", "lesson": "uptime shows load.", "prompt": "Show load.", "accept": ["uptime"],
         "timeLimit": 20},
        {"id": "t2", "type": "multiple-choice", "prompt": "Pick A.", "timeLimit": 10,
         "choices": [{"id": "A", "text": "a"}, {"id": "B", "text": "b"}], "answer": "A"},
        {"id": "t3", "type": "true-false", "prompt": "Untimed.",
         "choices": [{"id": "A", "text": "True"}, {"id": "B", "text": "False"}], "answer": "A"}]})


def test_late_answers_and_timeouts_count_as_wrong():
    deck = _timed_deck()
    s = QuizSession.create(deck, shuffle_questions=False, seed=1)
    assert s.timed and s.lessons and s.time_limit(deck.question("t1")) == 20
    late = s.answer("uptime", elapsed=21.5)
    assert late.timed_out and not late.correct
    s.next()
    out = s.timeout()
    assert out.timed_out and not out.correct and out.answer == ("A",)
    s.next()
    assert s.answer("A", elapsed=999).correct  # untimed question: elapsed is ignored
    s.next()
    r = s.results()
    assert r.score == 1 and r.timed_out == ["t1", "t2"] and len(r.missed) == 2
    restored = QuizSession.restore(deck, s.to_dict())
    assert restored.results().timed_out == ["t1", "t2"]


def test_timers_can_be_turned_off():
    deck = _timed_deck()
    s = QuizSession.create(deck, shuffle_questions=False, seed=1, timed=False, lessons=False)
    assert not s.timed and not s.lessons and s.time_limit(deck.question("t1")) is None
    assert s.answer("uptime", elapsed=500).correct


def test_timeout_and_elapsed_are_checked():
    deck = _timed_deck()
    s = QuizSession.create(deck, shuffle_questions=False, seed=1)
    with pytest.raises(InvalidArgumentError):
        s.answer("uptime", elapsed=-1)
    s.answer("uptime", elapsed=3)
    with pytest.raises(QuizStateError):
        s.timeout()


def test_exam_pace_matches_the_website():
    assert [exam_pace(n) for n in (1, 5, 10, 50, 100, 5000)] == [2, 6, 12, 60, 120, MAX_EXAM_MINUTES]


def test_an_exam_has_one_clock_and_can_be_handed_in(deck):
    s = QuizSession.create(deck, exam_minutes=10, seed=1)
    assert s.exam_minutes == 10 and not s.timed and not s.lessons
    assert QuizSession.restore(deck, s.to_dict()).exam_ends_at == s.exam_ends_at
    assert QuizSession.create(deck).exam_ends_at is None
    _, q, _ = s.current()
    s.answer(list(q.answer) if q.is_multi else q.accept[0] if q.is_command else q.answer[0], elapsed=3.14159)
    s.next()
    s.state["startedAt"] = "2026-01-01T00:00:00.000Z"
    s.finish()
    r = s.results()
    assert r.score == 1 and len(r.unanswered) == r.total - 1 == len(r.missed)
    assert s.state["responses"][0]["seconds"] == 3.1
    assert s.state["finishedAt"].startswith("2026-01-01T00:10:00")
    with pytest.raises(QuizStateError):
        s.finish()


@pytest.mark.parametrize("minutes", [0, -1, 1.5, True, "30", 601])
def test_bad_exam_minutes_are_refused(deck, minutes):
    with pytest.raises(InvalidArgumentError):
        QuizSession.create(deck, exam_minutes=minutes)
    saved = QuizSession.create(deck, exam_minutes=5).to_dict()
    saved["settings"]["examMinutes"] = minutes
    with pytest.raises(QuizStateError):
        QuizSession.restore(deck, saved)
