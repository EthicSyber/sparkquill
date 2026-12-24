"""Typed answers ("command" questions): matching rules, model and engine."""
from __future__ import annotations

import json

import pytest

from sparkquill import Deck, QuizSession
from sparkquill.errors import ErrorCode, InvalidArgumentError, QuizStateError
from sparkquill.matching import MATCH_MODES, MAX_INPUT, code_key, is_match, regex_problem
from tests.conftest import FIXTURES

CASES = json.loads((FIXTURES / "matching.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[f"{c['mode']}-{i}" for i, c in enumerate(CASES)])
def test_shared_matching_cases(case):
    got = is_match(case["input"], case["accept"], case["mode"], case["caseSensitive"],
                   multiline=case.get("multiline", False), language=case.get("language", ""))
    assert got is case["expected"]


def test_every_mode_is_covered_by_the_shared_cases():
    assert {c["mode"] for c in CASES} == set(MATCH_MODES)


def test_unknown_mode_is_refused():
    with pytest.raises(InvalidArgumentError):
        is_match("x", ["x"], "fuzzy")


def test_code_key_keeps_strings_and_word_gaps():
    assert code_key("x = 'a  b'") == "x='a  b'"
    assert code_key("return  x") == "return x"
    assert code_key("print( 1 )") == "print(1)"


def test_regex_problems_are_reported_plainly():
    assert regex_problem(r"\d+") is None
    assert "not a valid" in regex_problem("(")
    assert "named groups" in regex_problem("(?<n>a)")
    assert "Python-only" in regex_problem("(?P<n>a)")


def commands_deck():
    return Deck.from_dict(json.loads((FIXTURES / "valid" / "commands.json").read_text(encoding="utf-8")))


def test_model_round_trips_command_questions():
    deck = commands_deck()
    q = deck.questions[0]
    assert q.is_command and q.choices == () and q.answer == ()
    assert q.is_correct("sh ip ro") and not q.is_correct("show ip")
    assert Deck.from_dict(deck.to_dict()).to_dict() == deck.to_dict()


def test_engine_scores_typed_answers_and_restores():
    deck = commands_deck()
    s = QuizSession.create(deck, seed=1, shuffle_questions=False)
    _, q, shown = s.current()
    assert q.is_command and shown == ()
    with pytest.raises(QuizStateError) as info:
        s.answer("   ")
    assert info.value.code == ErrorCode.QUIZ_ANSWER_INVALID
    with pytest.raises(QuizStateError):
        s.answer("x" * (MAX_INPUT + 1))
    out = s.answer("nope")
    assert not out.correct and out.answer == q.accept
    again = QuizSession.restore(deck, s.to_dict())
    again.next()
    while not again.is_complete:
        _, q, _ = again.current()
        again.answer(q.accept[0] if q.match != "regex" else "x")
        again.next()
    r = again.results()
    assert r.missed[0][0].id == deck.questions[0].id and r.missed[0][2] == "nope"
