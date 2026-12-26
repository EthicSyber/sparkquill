"""The wording of the shipped decks: no repeated questions, no choices that break when shuffled, no typed
question that points at choices it doesn't show."""
from __future__ import annotations

import re
from collections import defaultdict

import pytest

from sparkquill.files import load_decks_dir

from .conftest import ROOT

QUESTIONS = [(f"{deck.id}/{q.id}", q) for _, deck in load_decks_dir(ROOT / "decks").decks for q in deck]

# Mistakes that were in the decks once. Lessons misspell words on purpose, so only decks are checked.
MISSPELT = re.compile(
    r"\b(recieved?|fullfil\w*|perferred|percieved|ommitted|physcial|seperate\w*|occured|definately|"
    r"neccessary|accross|existance|paramater\w*|enviroment\w*|retreive\w*|succesful\w*)\b", re.IGNORECASE)
# "permit tcp any any" and "true true" are real output
REPEATED = re.compile(r"(?<![\w.`'\"/-])(?!any |true |false )([a-z]{3,}) \1(?![\w`'\"/=(-])")
# Answers are shuffled, so "Both B and C" or "option D" can point at the wrong line.
BY_LETTER = re.compile(
    r"\b(both|neither) \(?[A-F]\)? (and|n?or) \(?[A-F]\b|\b(option|choice|answer)s? \(?[A-F]\b(?!\w)", re.IGNORECASE)
BY_POSITION = re.compile(r"^(all|none|both) (of )?(the )?(above|below)\b|\bof the above\b", re.IGNORECASE)
SECOND_THOUGHTS = re.compile(r"\b(wait|let's (double|re-?verify|re-?check|look closely))\b,?", re.IGNORECASE)


def prose(q) -> list[str]:
    return [q.prompt, q.explanation or "", *(c.text for c in q.choices or ())]


def test_no_question_appears_twice():
    seen = defaultdict(list)
    for where, q in QUESTIONS:
        words = re.sub(r"\W+", " ", q.prompt).strip().lower()
        seen[words, q.code or ""].append(where)
    assert [places for places in seen.values() if len(places) > 1] == []


@pytest.mark.parametrize("pattern", [MISSPELT, REPEATED], ids=["misspelt", "repeated-word"])
def test_no_known_typos(pattern):
    found = [(where, m.group()) for where, q in QUESTIONS for text in prose(q) for m in pattern.finditer(text)]
    assert found == []


def test_no_answer_depends_on_the_order_of_the_choices():
    found = [(where, c.text) for where, q in QUESTIONS for c in q.choices or ()
             if BY_LETTER.search(c.text) or BY_POSITION.search(c.text)]
    found += [(where, m.group()) for where, q in QUESTIONS for m in BY_LETTER.finditer(q.explanation or "")]
    assert found == []


def test_explanations_are_final():
    found = [(where, m.group()) for where, q in QUESTIONS for m in SECOND_THOUGHTS.finditer(q.explanation or "")
             if m.group().endswith(",") or m.group(2)]
    assert found == []


POINTS_AT_CHOICES = re.compile(
    r"\bwhich (one )?of (these|the following)\b|\b(which|what) (option|choice|answer)\b|\bbelow (is|are) correct\b", re.IGNORECASE)


def test_typed_questions_do_not_mention_choices():
    found = [(where, m.group()) for where, q in QUESTIONS if q.is_command for m in POINTS_AT_CHOICES.finditer(q.prompt)]
    assert found == []


def test_typed_questions_never_show_a_pattern_as_the_answer():
    """A regex is unreadable as an answer, so the question names a readable one (``example``)."""
    assert [where for where, q in QUESTIONS if q.is_command and q.match == "regex" and not q.example] == []
