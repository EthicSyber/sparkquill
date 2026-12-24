"""Exam topics: the files in exams/, the decks made from them, and the command."""
from __future__ import annotations

import copy
import json

import pytest

from sparkquill.cli import run as main
from sparkquill.engine import QuizSession, mock_plan
from sparkquill.errors import DeckLoadError, ExamTopicsError
from sparkquill.exams import build_exam_catalog, check_exams, exam_deck, exam_domains, exam_topics, load_exam, load_exams_dir, topic_deck, validate_exam
from sparkquill.files import load_decks_dir
from sparkquill.labs import load_labs_dir
from sparkquill.models import Deck

from .conftest import ROOT

DECKS = {deck.id: deck for _, deck in load_decks_dir(ROOT / "decks").decks}
EXAMS = load_exams_dir(ROOT / "exams")

SMALL = {
    "schema": "sparkquill.exam/1", "id": "ccna", "version": "1", "source": "https://example.org/topics", "checked": "2026-12-24",
    "mock": {"questions": 2, "minutes": 10, "note": "A note."},
    "domains": [
        {"id": "1", "title": "First", "weight": 60, "topics": [{"id": "1.1", "title": "One", "questions": {"net": ["q1", "q2"]}, "labs": ["l1"]}]},
        {"id": "2", "title": "Second", "weight": 40, "topics": [{"id": "2.1", "title": "Two", "questions": {"net": ["q3"]}}]},
        {"id": "base", "title": "Background", "topics": [{"id": "base-x", "title": "More", "questions": {"net": ["q4"]}}]},
    ],
}


def deck(count=4, tags=("ccna",)):
    return Deck.from_dict({"schema": "sparkquill.deck/1", "id": "net", "title": "Net", "tags": list(tags), "questions": [
        {"id": f"q{n}", "type": "command", "prompt": f"Say {n}", "accept": [str(n)]} for n in range(1, count + 1)]})


def changed(change):
    data = copy.deepcopy(SMALL)
    change(data)
    return data


def test_a_good_file_has_no_problems():
    assert validate_exam(SMALL) == []
    assert [d["title"] for d in exam_domains(SMALL)] == ["First", "Second"]
    without = changed(lambda d: (d.pop("mock"), [x.pop("weight", None) for x in d["domains"]]))
    assert validate_exam(without) == [] and len(exam_domains(without)) == 3


@pytest.mark.parametrize("change, path", [
    (lambda d: d.update(schema="other"), "schema"),
    (lambda d: d.update(id="nope"), "id"),
    (lambda d: d.update(more=1), "more"),
    (lambda d: d.update(source="http://example.org"), "source"),
    (lambda d: d.update(checked="24-12-2026"), "checked"),
    (lambda d: d["mock"].update(questions=True), "mock.questions"),
    (lambda d: d["mock"].update(minutes=0), "mock.minutes"),
    (lambda d: d.update(domains=[]), "domains"),
    (lambda d: d["domains"][0].update(weight=50), "domains"),
    (lambda d: d["domains"][0].update(weight="60"), "domains[0].weight"),
    (lambda d: d["domains"][1].update(title="First"), "domains[1].title"),
    (lambda d: d["domains"][0].update(topics=[]), "domains[0].topics"),
    (lambda d: d["domains"][0]["topics"][0].update(id="A 1"), "domains[0].topics[0].id"),
    (lambda d: d["domains"][1]["topics"][0].update(id="1.1"), "domains[1].topics[0].id"),
    (lambda d: d["domains"][0]["topics"][0].update(labs=["l1", "l1"]), "domains[0].topics[0].labs"),
    (lambda d: d["domains"][0]["topics"][0].update(guides="x"), "domains[0].topics[0].guides"),
    (lambda d: d["domains"][0]["topics"][0].update(questions={}), "domains[0].topics[0].questions"),
    (lambda d: d["domains"][1]["topics"][0]["questions"].update(net=["q1"]), "domains[1].topics[0].questions.net"),
    (lambda d: [x.pop("weight", None) for x in d["domains"]], "mock"),
])
def test_problems_name_their_place(change, path):
    assert path in [i["path"] for i in validate_exam(changed(change))]


def test_weights_may_be_rounded():
    assert validate_exam(changed(lambda d: d["domains"][0].update(weight=61))) == []


def test_loading_a_bad_file(tmp_path):
    for name, text in (("ccna.json", "{"), ("ccna.json", "[]"), ("other.json", json.dumps(SMALL))):
        (tmp_path / name).write_text(text, encoding="utf-8")
        with pytest.raises(ExamTopicsError) as err:
            load_exam(tmp_path / name)
        assert err.value.issues
    with pytest.raises(ExamTopicsError):
        load_exam(tmp_path / "missing.json")


def test_names_must_exist_and_nothing_tagged_is_left_out(tmp_path):
    (tmp_path / "ccna.json").write_text(json.dumps(SMALL), encoding="utf-8")
    labs = [{"id": "l1", "tags": ["ccna"]}]
    assert check_exams(tmp_path, [deck()], labs) == ([], [SMALL])
    assert "without a topic: q5" in check_exams(tmp_path, [deck(5)], labs)[0][0]
    assert check_exams(tmp_path, [deck(5, tags=())], labs)[0] == []
    assert "don't exist: net q4" in check_exams(tmp_path, [deck(3)], labs)[0][0]
    assert 'lab "l2" has no topic' in check_exams(tmp_path, [deck()], [*labs, {"id": "l2", "tags": ["ccna"]}])[0][0]
    assert "a lab that doesn't exist" in check_exams(tmp_path, [deck()], [])[0][0]
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    assert "only <exam tag>.json" in check_exams(tmp_path, [deck()], labs)[0][0]
    assert check_exams(tmp_path / "nowhere", [], []) == ([], [])


def test_study_guides_must_exist_and_share_a_deck(tmp_path):
    data = changed(lambda d: d["domains"][0]["topics"][0].update(guides=["net-reference/one"]))
    (tmp_path / "ccna.json").write_text(json.dumps(data), encoding="utf-8")
    labs = [{"id": "l1", "tags": ["ccna"]}]
    assert check_exams(tmp_path, [deck()], labs)[0] == []
    assert check_exams(tmp_path, [deck()], labs, {"net-reference/one": ("net",)})[0] == []
    assert "a study guide that doesn't exist" in check_exams(tmp_path, [deck()], labs, {})[0][0]
    assert "none of the topic's decks" in check_exams(tmp_path, [deck()], labs, {"net-reference/one": ("other",)})[0][0]


def test_the_published_exams_fit_the_library():
    problems, exams = check_exams(ROOT / "exams", DECKS.values(), [lab for _, lab in load_labs_dir(ROOT / "labs").labs])
    assert problems == [] and [e["id"] for e in exams] == [e["id"] for e in EXAMS]


@pytest.mark.parametrize("exam", EXAMS, ids=lambda e: e["id"])
def test_every_topic_can_be_practised(exam):
    for topic in exam_topics(exam):
        made = topic_deck(exam, topic["id"], DECKS)
        assert len(made.questions) == sum(map(len, topic["questions"].values())) >= 5, topic["id"]
        assert QuizSession.create(made).state["order"]
    whole = exam_deck(exam, DECKS)
    assert {q.category for q in whole.questions} == {d["title"] for d in exam_domains(exam)}
    if "mock" in exam:
        plan = mock_plan(whole)
        assert (plan.questions, plan.minutes) == (exam["mock"]["questions"], exam["mock"]["minutes"])


def test_a_topic_deck_keeps_where_questions_come_from():
    made = topic_deck(SMALL, "1.1", {"net": deck()})
    assert made.id == "topic:ccna/1.1" and [q.id for q in made.questions] == ["net/q1", "net/q2"]
    with pytest.raises(DeckLoadError):
        topic_deck(SMALL, "9.9", {"net": deck()})
    with pytest.raises(DeckLoadError):
        topic_deck(SMALL, "1.1", {})


def test_the_catalog_lists_decks_and_labs_once():
    entry = build_exam_catalog([SMALL])["exams"][0]
    assert entry == {"id": "ccna", "file": "ccna.json", "name": "CCNA", "title": "Cisco CCNA (200-301)", "topics": 3, "decks": ["net"], "labs": ["l1"]}


def test_the_command(monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    assert main(["exams"]) == 0 and "ccna" in capsys.readouterr().out
    assert main(["exams", "ccna"]) == 0 and "play topic:ccna/1.1" in capsys.readouterr().out
    assert main(["exams", "ccna", "--json"]) == 0 and json.loads(capsys.readouterr().out)["id"] == "ccna"
    assert main(["info", "topic:ccna/3.4"]) == 0 and "HSRP and VRRP" in capsys.readouterr().out
    assert main(["exams", "nope"]) == 1
    assert main(["info", "topic:ccna/nope"]) == 1
