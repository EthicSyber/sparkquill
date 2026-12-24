"""Ordering, matching and multiline questions in the engine and the terminal quiz."""
import io
import json

import pytest

from sparkquill import Deck, QuizSession, QuizStateError
from sparkquill.models import sort_options
from sparkquill.tui import Console, play
from tests.conftest import FIXTURES

RAW = json.loads((FIXTURES / "valid" / "arrange.json").read_text(encoding="utf-8"))
DECK = Deck.from_dict(RAW)


def run_of(qid, **options):
    return QuizSession.create(DECK, question_ids=[qid], **options)


def test_round_trip():
    assert Deck.from_dict(DECK.to_dict()) == DECK


def test_ordering_is_mixed_up_and_judged_in_order():
    for seed in range(40):
        for shuffle in (True, False):
            shown = [c.id for c in run_of("osi", seed=seed, shuffle_choices=shuffle).current()[2]]
            assert sorted(shown) == ["A", "B", "C"] and shown != ["B", "C", "A"]
    s = run_of("osi")
    with pytest.raises(QuizStateError):
        s.answer(["B", "C"])
    assert s.answer(["B", "C", "A"]).correct
    wrong = run_of("osi")
    assert not wrong.answer(["A", "C", "B"]).correct
    wrong.next()
    question, chosen, _ = wrong.results().missed[0]
    assert [c.id for c in chosen] == ["A", "C", "B"]
    assert question.right_text == "Physical → Data link → Network"


def test_matching():
    q = DECK.question("ports")
    assert q.options == ("22", "53", "80", "443")
    for bad in ({"A": "22"}, {"A": "22", "B": "99"}, "A", {"A": "22", "B": "53", "Z": "80"}):
        with pytest.raises(QuizStateError):
            run_of("ports").answer(bad)
    assert run_of("ports").answer({"B": "53", "A": "22"}).correct
    s = run_of("ports")
    assert s.answer({"A": "53", "B": "53"}).correct is False
    s = QuizSession.restore(DECK, json.loads(json.dumps(s.to_dict())))
    s.next()
    assert s.results().missed[0][2] == "SSH → 53; DNS → 53"
    assert q.right_text == "SSH → 22; DNS → 53"


def test_unanswered_in_an_exam():
    s = QuizSession.create(DECK, exam_minutes=5)
    s.finish()
    assert len(s.results().unanswered) == len(DECK)
    QuizSession.restore(DECK, s.to_dict())


def test_sorted_options():
    assert sort_options(["443", "udp", "53", "TCP", "A 1"]) == ["53", "443", "A 1", "TCP", "udp"]


def replies(session, right):
    """What to type for each question, in the order the session asks them."""
    out = []
    for qid in session.state["order"]:
        q = DECK.question(qid)
        shown = [q.choice(c) for c in session.state["choiceOrder"][qid]]
        if q.is_ordering:
            keys = [str([c.id for c in shown].index(a) + 1) for a in q.answer]
            out.append(" ".join(keys if right else reversed(keys)))
        elif q.is_matching:
            keys = ["ABCDEFGH"[q.options.index(c.pair)] for c in shown]
            out += ["z", "a", " ".join(keys) if right else " ".join("a" for _ in keys)]
        elif q.multiline:
            out += ["int g0/1", " ip add 192.0.2.1 255.255.255.0", *(["no shut"] if right else []), ""]
        else:
            out.append(q.example if right else "nmap")
    return out


@pytest.mark.parametrize("right", [True, False])
@pytest.mark.parametrize("exam", [None, 9])
def test_in_the_terminal(right, exam):
    session = QuizSession.create(DECK, exam_minutes=exam)
    lines = iter(replies(session, right))
    out = io.StringIO()
    assert play(DECK, session, console=Console(out), read=lambda _: next(lines)) == (100 if right else 0)
    text = out.getvalue()
    assert ("Answer: Physical → Data link → Network" in text) is not right
    if not right:
        assert "nmap -p- 192.0.2.5" in text and "nmap +(" not in text
