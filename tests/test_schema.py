"""The Python validator against the shared fixtures and schema/deck.schema.json."""
import json

import pytest

from sparkquill.errors import DeckValidationError, QuestionValidationError
from sparkquill.schema import (CHOICE_KEYS, DECK_KEYS, DIFFICULTIES, LIMITS, QUESTION_KEYS, QUESTION_TYPES,
                               check_deck, js_length, slugify, validate_deck, validate_question)
from tests.conftest import FIXTURES, ROOT

EXPECTED = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", sorted((FIXTURES / "invalid").glob("*.json")), ids=lambda p: p.stem)
def test_invalid_fixtures(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    with pytest.raises(DeckValidationError) as info:
        validate_deck(raw)
    assert info.value.issues == EXPECTED[f"invalid/{path.stem}"]


@pytest.mark.parametrize("path", sorted((FIXTURES / "valid").glob("*.json")), ids=lambda p: p.stem)
def test_valid_fixtures(path):
    assert validate_deck(json.loads(path.read_text(encoding="utf-8"))) == EXPECTED[f"valid/{path.stem}"]


def test_fixtures_are_current():
    import subprocess
    import sys
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_fixtures.py"), "--check"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout


def test_reports_every_problem_at_once():
    raw = json.loads((FIXTURES / "valid" / "minimal.json").read_text(encoding="utf-8"))
    raw.update(id="Bad", title="", extra=1)
    raw["questions"][0]["answer"] = "Z"
    _, issues = check_deck(raw)
    assert {i["path"] for i in issues} == {"id", "title", "extra", "questions[0].answer"}


def test_validated_deck_is_a_fresh_normalised_copy(full_dict):
    deck = validate_deck(full_dict)
    assert deck["title"] == "Everything deck"
    assert deck["tags"] == ["ccna", "networking"]
    assert deck["questions"][0]["code"] == "R1# show ip route\n  O  10.0.0.0/8 [110/2]"
    assert deck["questions"][2]["answer"] == ["A", "B"]
    assert full_dict["title"] == "  Everything deck  "
    assert validate_deck(deck) == deck


def test_lengths_count_like_javascript():
    assert js_length("abc") == 3
    assert js_length("😀") == 2


def test_question_errors():
    with pytest.raises(QuestionValidationError):
        validate_question({"id": "q1"})


def test_slugify():
    assert slugify("CCNA: Routing & OSPF!") == "ccna-routing-ospf"
    assert slugify("Café déjà vu") == "cafe-deja-vu"
    assert slugify("   ") == "deck"


def test_matches_the_json_schema_file():
    schema = json.loads((ROOT / "schema" / "deck.schema.json").read_text(encoding="utf-8"))
    q = schema["$defs"]["question"]["properties"]
    assert tuple(schema["properties"]) == DECK_KEYS
    assert tuple(q) == QUESTION_KEYS
    assert tuple(schema["$defs"]["choice"]["properties"]) == CHOICE_KEYS
    assert tuple(q["type"]["enum"]) == QUESTION_TYPES
    assert tuple(q["difficulty"]["enum"]) == DIFFICULTIES
    assert q["prompt"]["maxLength"] == LIMITS["maxPrompt"]
    assert q["choices"]["maxItems"] == LIMITS["maxChoices"]
    assert schema["properties"]["questions"]["maxItems"] == LIMITS["maxQuestions"]


def test_limits_match_the_web_app():
    import re
    js = (ROOT / "web/assets/js/core/schema.js").read_text(encoding="utf-8")
    block = js[js.index("export const LIMITS"):js.index("});", js.index("export const LIMITS"))]
    assert {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", block)} == dict(LIMITS)
