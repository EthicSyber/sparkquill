"""Models, files and CSV."""
import json

import pytest

from sparkquill import Deck, load_deck, load_decks_dir, save_deck
from sparkquill.csvio import deck_from_csv_text, deck_to_csv_text
from sparkquill.errors import (DeckLoadError, DeckValidationError, ErrorCode, ImportExportError, LegacyFormatError)
from sparkquill.files import dumps_deck, read_json
from tests.conftest import FIXTURES, ROOT


# --- models -------------------------------------------------------------------

def test_model_round_trip(deck, full_dict):
    assert Deck.from_dict(deck.to_dict()) == deck
    q3 = deck.question("q3")
    assert q3.is_multi and q3.answer == ("A", "B")
    assert q3.is_correct({"B", "A"}) and not q3.is_correct("A")
    assert [c.text for c in q3.correct_choices] == ["OSPF", "EIGRP"]
    assert deck.categories == ["Routing", "Routing Table"]
    assert deck.difficulties == ["entry", "intermediate", "expert"]
    stats = deck.stats()
    assert stats["questions"] == 3 and stats["with_exhibit"] == 1
    with pytest.raises(KeyError):
        deck.question("nope")


def test_models_are_immutable(deck):
    with pytest.raises(AttributeError):
        deck.title = "x"


# --- files --------------------------------------------------------------------

def test_save_and_load_are_canonical(tmp_path, deck):
    path = save_deck(deck, tmp_path / "fixture-full.json")
    text = path.read_text(encoding="utf-8")
    assert text.startswith('{\n  "$schema": "../schema/deck.schema.json",\n  "schema": "sparkquill.deck/1"')
    assert text.endswith("\n")
    assert load_deck(path) == deck
    assert dumps_deck(load_deck(path)) == text


def test_shipped_decks_are_canonical():
    for path in sorted((ROOT / "decks").glob("*.json")):
        deck = load_deck(path, check_filename=True)
        assert path.read_text(encoding="utf-8") == dumps_deck(deck), f"{path.name}: run sparkquill build / re-save"


def test_shipped_decks_total():
    report = load_decks_dir(ROOT / "decks")
    assert report.ok
    assert len(report.decks) == 162
    assert sum(len(d) for _, d in report.decks) == 12877
    timed = [q for _, d in report.decks for q in d if q.time_limit]
    assert len(timed) >= 40 and all(q.lesson or q.category for q in timed)
    # the nine decks from the projects SparkQuill replaced still hold their 308 questions (what came later has higher numbers)
    last = {"ccna-subnetting": 67, "ccna-switching": 40, "ccna-routing": 90, "ccna-security": 25, "ccna-labs": 30,
            "ccna-mixed-expert": 15, "osi-model": 11, "http-status-codes": 21, "computing-trivia": 10}
    assert sum(int(q.id[1:]) <= last[d.id] for _, d in report.decks if d.id in last for q in d) == 308


def test_cyber_decks_have_original_question_disclaimer():
    for deck_id in ("security-plus", "cysa-plus", "pentest-plus", "secai-plus", "ejpt", "ceh", "oscp", "cpent"):  # cert decks
        deck = load_deck(ROOT / "decks" / f"{deck_id}.json", check_filename=True)
        assert "cybersecurity" in deck.tags
        assert "Not affiliated with or endorsed by" in deck.description
        assert all(q.explanation for q in deck.questions), deck_id


def test_read_json_errors(tmp_path):
    with pytest.raises(DeckLoadError) as info:
        read_json(tmp_path / "missing.json")
    assert info.value.code is ErrorCode.DECK_NOT_FOUND
    bad = tmp_path / "bad.json"
    bad.write_text('{"a": 1,}', encoding="utf-8")
    with pytest.raises(DeckLoadError) as info:
        read_json(bad)
    assert info.value.code is ErrorCode.DECK_PARSE_FAILED and info.value.details["line"] == 1
    big = tmp_path / "big.json"
    big.write_bytes(b" " * (2 * 1024 * 1024 + 1))
    with pytest.raises(ImportExportError) as info:
        read_json(big)
    assert info.value.code is ErrorCode.IMPORT_TOO_LARGE
    latin = tmp_path / "latin.json"
    latin.write_bytes('{"t": "caf\xe9"}'.encode("latin-1"))
    with pytest.raises(ImportExportError):
        read_json(latin)


@pytest.mark.parametrize("name", ["legacy-ccna", "legacy-quizmodel", "random-json"])
def test_strict_loading_refuses_other_formats(name):
    with pytest.raises(LegacyFormatError) as info:
        load_deck(FIXTURES / "uploads" / f"{name}.json")
    assert info.value.message == f"{name}.json is not a SparkQuill deck."
    assert "sparkquill.deck/1" in info.value.hint


def test_deck_folder_is_strict(tmp_path, deck):
    save_deck(deck, tmp_path / "fixture-full.json")
    save_deck(deck, tmp_path / "wrong-name.json")
    (tmp_path / "notes.txt").write_text("hi", encoding="utf-8")
    (tmp_path / "README.md").write_text("allowed", encoding="utf-8")
    (tmp_path / "old.json").write_text(json.dumps([{"question": "q", "answers": ["a"]}]), encoding="utf-8")
    report = load_decks_dir(tmp_path)
    assert [p.name for p, _ in report.decks] == ["fixture-full.json"]
    assert sorted(p.name for p, _ in report.errors) == ["notes.txt", "old.json", "wrong-name.json"]


def test_atomic_write_leaves_no_temp_files(tmp_path, deck):
    save_deck(deck, tmp_path / "d.json")
    assert [p.name for p in tmp_path.iterdir()] == ["d.json"]
    with pytest.raises(DeckValidationError):
        save_deck({"schema": "sparkquill.deck/1"}, tmp_path / "bad.json")
    assert not (tmp_path / "bad.json").exists()


# --- CSV ----------------------------------------------------------------------

def test_csv_round_trip(deck):
    text = deck_to_csv_text(deck)
    again = deck_from_csv_text(text, title=deck.title, deck_id=deck.id)
    assert again.questions == deck.questions


def test_csv_infers_type_and_ids():
    text = "prompt,choice_a,choice_b,choice_c,answer\nPick two,a,b,c,A|C\nOne?,x,y,,b\n"
    d = deck_from_csv_text(text, title="T", deck_id="t")
    assert d.questions[0].type == "multi-select" and d.questions[0].answer == ("A", "C")
    assert d.questions[1].answer == ("B",) and [q.id for q in d.questions] == ["q1", "q2"]


def test_csv_rejects_unknown_columns_and_reports_rows():
    with pytest.raises(ImportExportError) as info:
        deck_from_csv_text("prompt,choice_a,choice_b,answer,colour\n", title="T", deck_id="t")
    assert "colour" in info.value.message
    with pytest.raises(DeckValidationError) as info:
        deck_from_csv_text("prompt,choice_a,choice_b,answer\nOk?,a,b,A\nBad?,a,b,Z\n", title="T", deck_id="t")
    assert info.value.issues[0]["path"] == "row 3.answer"


def test_csv_round_trips_typed_answers():
    from tests.test_matching import commands_deck
    deck = commands_deck()
    text = deck_to_csv_text(deck)
    assert '"show ip route\nshow route"' in text
    again = deck_from_csv_text(text, title=deck.title, deck_id=deck.id)
    assert again.questions == deck.questions


def test_csv_typed_rows_infer_type_and_report_mistakes():
    text = 'prompt,accept,case_sensitive\nList files,"ls -la\nls -al",yes\n'
    q = deck_from_csv_text(text, title="T", deck_id="t").questions[0]
    assert q.is_command and q.accept == ("ls -la", "ls -al") and q.case_sensitive is True
    with pytest.raises(DeckValidationError) as info:
        deck_from_csv_text("prompt,type,accept,case_sensitive,choice_a\nX,command,x,maybe,a\n", title="T", deck_id="t")
    paths = {i["path"]: i["message"] for i in info.value.issues}
    assert "must be true or false" in paths["row 2.caseSensitive"]
    assert "not used by command questions" in paths["row 2.choices"]
    with pytest.raises(DeckValidationError) as info:
        deck_from_csv_text("prompt,choice_a,choice_b,answer,shell\nX,a,b,A,$\n", title="T", deck_id="t")
    assert info.value.issues[0]["path"] == "row 2.shell"


def test_csv_keeps_ordering_matching_and_multiline_questions():
    import json
    from tests.conftest import FIXTURES
    deck = Deck.from_dict(json.loads((FIXTURES / "valid" / "arrange.json").read_text(encoding="utf-8")))
    back = deck_from_csv_text(deck_to_csv_text(deck), title=deck.title, deck_id=deck.id)
    assert back == deck
    rows = "type,prompt,choice_a,choice_b,choice_c,pair_a,pair_b,answer\nordering,Sort,a,b,c,,,C|A\nmatching,Match,a,b,,1,,\n"
    with pytest.raises(DeckValidationError) as info:
        deck_from_csv_text(rows, title="T", deck_id="t")
    assert [i["path"] for i in info.value.issues] == ["row 2.answer", "row 3.choices[1].pair"]
