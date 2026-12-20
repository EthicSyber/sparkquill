"""Regenerate the shared validation fixtures in tests/fixtures/.

    python scripts/make_fixtures.py          # rewrite fixtures + expected.json
    python scripts/make_fixtures.py --check  # exit 1 if they are out of date

The Python validator writes ``expected.json``; the JavaScript tests read the
same file, so any difference between the two validators fails CI. Review the
diff of expected.json whenever you change a validation rule.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

from sparkquill.schema import check_deck

ROOT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

BASE = {"schema": "sparkquill.deck/1", "id": "fixture", "title": "Fixture deck", "questions": [
    {"id": "q1", "type": "multiple-choice", "prompt": "Which layer routes packets?",
     "choices": [{"id": "A", "text": "Network"}, {"id": "B", "text": "Transport"}, {"id": "C", "text": "Session"}],
     "answer": "A"}]}

FULL = {"$schema": "../schema/deck.schema.json", "schema": "sparkquill.deck/1", "id": "fixture-full",
        "title": "  Everything deck  ", "description": "Uses every field.", "tags": ["CCNA", "ccna", "Networking"],
        "questions": [
            {"id": "q1", "type": "multiple-choice", "prompt": "Which route wins?",
             "code": "\n\nR1# show ip route\n  O  10.0.0.0/8 [110/2]   \n\n",
             "choices": [{"id": "A", "text": "O"}, {"id": "B", "text": "S"}], "answer": "A",
             "category": "Routing Table", "difficulty": "expert", "explanation": "Longest match."},
            {"id": "q2", "type": "true-false", "prompt": "Switches flood unknown unicast.",
             "choices": [{"id": "A", "text": "True"}, {"id": "B", "text": "False"}], "answer": "A",
             "difficulty": "entry"},
            {"id": "q3", "type": "multi-select", "prompt": "Pick the routing protocols.",
             "choices": [{"id": "A", "text": "OSPF"}, {"id": "B", "text": "EIGRP"}, {"id": "C", "text": "STP"}],
             "answer": ["A", "B", "A"], "category": "Routing", "difficulty": "intermediate"}]}


def q0(d):
    return d["questions"][0]


def invalid_cases():
    def case(fn):
        d = copy.deepcopy(BASE)
        result = fn(d)
        return d if result is None else result
    return {
        "not-an-object": case(lambda d: [d]),
        "wrong-schema": case(lambda d: d.update(schema="sparkquill.deck/2")),
        "unknown-deck-field": case(lambda d: d.update(author="me")),
        "unknown-question-field": case(lambda d: q0(d).update(hint="x")),
        "unknown-choice-field": case(lambda d: q0(d)["choices"][0].update(correct=True)),
        "bad-deck-id": case(lambda d: d.update(id="Bad Id")),
        "missing-title": case(lambda d: d.pop("title") and None),
        "blank-prompt": case(lambda d: q0(d).update(prompt="   ")),
        "empty-questions": case(lambda d: d.update(questions=[])),
        "bad-type": case(lambda d: q0(d).update(type="essay")),
        "answer-not-a-choice": case(lambda d: q0(d).update(answer="Z")),
        "duplicate-question-id": case(lambda d: d["questions"].append(copy.deepcopy(q0(d)))),
        "duplicate-choice-id": case(lambda d: q0(d)["choices"][1].update(id="A")),
        "duplicate-choice-text": case(lambda d: q0(d)["choices"][1].update(text="NETWORK")),
        "true-false-three-choices": case(lambda d: q0(d).update(type="true-false")),
        "multi-select-one-answer": case(lambda d: q0(d).update(type="multi-select", answer=["A"])),
        "multi-select-all-answers": case(lambda d: q0(d).update(type="multi-select", answer=["A", "B", "C"])),
        "multi-select-string-answer": case(lambda d: q0(d).update(type="multi-select", answer="A")),
        "single-answer-array": case(lambda d: q0(d).update(answer=["A"])),
        "difficulty-alias": case(lambda d: q0(d).update(difficulty="easy")),
        "too-many-choices": case(lambda d: q0(d).update(choices=[{"id": c, "text": c} for c in "ABCDEFGHI"])),
        "prompt-too-long-utf16": case(lambda d: q0(d).update(prompt="😀" * 2001)),
        "tags-not-array": case(lambda d: d.update(tags="ccna")),
        "wrong-types": case(lambda d: d.update(title=5, questions=[
            {"id": 1, "type": "multiple-choice", "prompt": ["x"], "choices": "AB", "answer": None}])),
        "schema-hint-not-string": case(lambda d: d.update({"$schema": 1})),
    }


def valid_cases():
    unicode_deck = copy.deepcopy(BASE)
    unicode_deck.update(id="fixture-unicode", title="Ünïcödé ⚡ deck")
    q0(unicode_deck)["prompt"] = "😀" * 1999 + "?"  # 3999 UTF-16 units: just inside the limit
    return {"minimal": BASE, "full": FULL, "unicode-at-limit": unicode_deck}


UPLOADS = {
    "legacy-ccna.json": {"Q1": {"type": "Multiple Choice", "category": "Routing", "text": "Q?",
                                "choices": {"A": "a", "B": "b"}, "answer_key": "A", "difficulty": "Entry",
                                "explanation": ""}},
    "legacy-quizmodel.json": [{"type": "multiple choice", "difficulty": "easy", "category": "x", "question": "Q?",
                               "correct_answer": "a", "answers": ["a", "b"]}],
    "random-json.json": {"hello": "world"},
}


def dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def render() -> dict[Path, str]:
    files: dict[Path, str] = {}
    expected: dict[str, object] = {}
    for name, obj in invalid_cases().items():
        files[ROOT / "invalid" / f"{name}.json"] = dump(obj)
        deck, issues = check_deck(obj)
        assert issues, f"{name} should be invalid"
        expected[f"invalid/{name}"] = issues
    for name, obj in valid_cases().items():
        files[ROOT / "valid" / f"{name}.json"] = dump(obj)
        deck, issues = check_deck(obj)
        assert not issues, (name, issues)
        expected[f"valid/{name}"] = deck
    for name, obj in UPLOADS.items():
        files[ROOT / "uploads" / name] = dump(obj)
    files[ROOT / "uploads" / "broken.json"] = '{"schema": "sparkquill.deck/1",,}\n'
    files[ROOT / "expected.json"] = dump(expected)
    return files


def main(argv: list[str]) -> int:
    files = render()
    if "--check" in argv:
        stale = [p for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT.parent.parent)}")
        return 1 if stale else 0
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    print(f"wrote {len(files)} fixture files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
