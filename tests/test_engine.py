import pytest

from sparkquill import QuizSession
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
