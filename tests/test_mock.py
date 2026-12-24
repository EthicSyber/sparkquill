"""Mock exams: how questions are shared out by domain, and what a run of one does."""
from __future__ import annotations

import io
import json
from collections import Counter

import pytest

from sparkquill.cli import run as main
from sparkquill.engine import QuizSession, mock_plan
from sparkquill.errors import InvalidArgumentError
from sparkquill.files import load_deck, load_decks_dir
from sparkquill.models import Deck

from .conftest import FIXTURES, ROOT

CASES = json.loads((FIXTURES / "mock.json").read_text(encoding="utf-8"))
DECKS = [deck for _, deck in load_decks_dir(ROOT / "decks").decks if deck.exam]


@pytest.mark.parametrize("deck", [Deck.from_dict(c["deck"]) for c in CASES] + DECKS, ids=lambda d: d.id)
def test_a_mock_is_shared_out_like_the_exam(deck):
    plan = mock_plan(deck)
    weights = dict(deck.exam.domains)
    assert sum(plan.shares.values()) == plan.questions <= deck.exam.questions
    for name, n in plan.shares.items():
        assert abs(n - plan.questions * weights[name] / sum(weights.values())) < 1
    if deck.exam.minutes:
        assert abs(plan.minutes / plan.questions - deck.exam.minutes / deck.exam.questions) < 1 / plan.questions + 1e-9

    session = QuizSession.create(deck, mock=True)
    picked = [deck.question(q) for q in session.state["order"]]
    assert len(set(session.state["order"])) == plan.questions
    assert Counter(q.category for q in picked) == {c: n for c, n in plan.shares.items() if n}
    assert session.exam_minutes == plan.minutes and not session.timed


def test_mocks_differ_and_repeat_with_a_seed():
    deck = Deck.from_dict(CASES[3]["deck"])
    first, second = (QuizSession.create(deck, mock=True, seed=s).state["order"] for s in (1, 2))
    assert set(first) != set(second)
    assert QuizSession.create(deck, mock=True, seed=1).state["order"] == first


def test_a_mock_picks_its_own_questions(deck):
    with pytest.raises(InvalidArgumentError, match="picks its own"):
        QuizSession.create(DECKS[0], mock=True, limit=5)
    plain = Deck(id="x", title="x", questions=deck.questions)
    assert mock_plan(plain) is None
    with pytest.raises(InvalidArgumentError, match="no mock exam"):
        QuizSession.create(plain, mock=True)
    assert QuizSession.create(DECKS[0], mock=True, exam_minutes=5).exam_minutes == 5


def test_every_published_cert_exam_covers_its_whole_deck():
    assert {d.id for d in DECKS} >= {"security-plus", "cysa-plus", "pentest-plus", "secai-plus", "ceh", "ejpt"}
    for deck in DECKS:
        assert {c for c, _ in deck.exam.domains} == set(deck.categories), deck.id
        assert 99 <= sum(w for _, w in deck.exam.domains) <= 101, deck.id  # EC-Council's own figures add up to 101
        assert mock_plan(deck).questions >= 20, deck.id


def test_cli(monkeypatch, capsys):
    path = str(ROOT / "decks" / "ejpt.json")
    assert main(["info", path]) == 0
    plan = mock_plan(load_deck(path))
    assert f"{plan.questions} questions in {plan.minutes} minutes" in capsys.readouterr().out
    monkeypatch.setattr("sys.stdin", io.StringIO(":q\nq\n"))
    main(["play", path, "--mock", "--no-xp"])
    assert f"{plan.questions} questions · {plan.minutes} minutes" in capsys.readouterr().out
    assert main(["play", path, "--mock", "--limit", "3"]) == 1
