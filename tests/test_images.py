"""Pictures in questions: the file checks, the terminal and CSV."""
from __future__ import annotations

import io

import pytest

from sparkquill.build import MAX_IMAGE_BYTES, check_images
from sparkquill.csvio import deck_from_csv_text, deck_to_csv_text
from sparkquill.engine import QuizSession
from sparkquill.files import load_decks_dir
from sparkquill.models import Deck
from sparkquill.tui import Console, play

from .conftest import ROOT

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9"/></svg>'
DECK = Deck.from_dict({"schema": "sparkquill.deck/1", "id": "pics", "title": "Pics", "questions": [
    {"id": "q1", "type": "true-false", "prompt": "Is it a loop?", "image": {"file": "loop.svg", "alt": "A, B and C in a ring."},
     "choices": [{"id": "A", "text": "True"}, {"id": "B", "text": "False"}], "answer": "A"}]})


def problems(tmp_path, content: str | None, name: str = "loop.svg") -> str:
    if content is not None:
        (tmp_path / name).write_text(content, encoding="utf-8")
    return "\n".join(check_images(tmp_path, [DECK]))


def test_a_good_picture_passes(tmp_path):
    assert problems(tmp_path, SVG) == ""


def test_missing_and_unused_pictures(tmp_path):
    assert "missing, but question pics/q1 shows it" in problems(tmp_path, None)
    assert "other.svg: no question shows it" in problems(tmp_path, SVG, "other.svg")


@pytest.mark.parametrize("bad", [
    '<script>x</script>', '<rect onload="x"/>', '<image href="http://192.0.2.1/x.png"/>', '<rect fill="url(#a)"/>',
    '<style>a{}</style>', '<foreignObject/>'])
def test_an_svg_may_hold_only_shapes_and_text(tmp_path, bad):
    assert "only shapes and text" in problems(tmp_path, SVG.replace("</svg>", bad + "</svg>"))


def test_size_and_viewbox(tmp_path):
    assert "larger than" in problems(tmp_path, SVG + " " * MAX_IMAGE_BYTES)
    assert "viewBox" in problems(tmp_path, SVG.replace(' viewBox="0 0 9 9"', ""))


def test_the_terminal_shows_the_words():
    out = io.StringIO()
    play(DECK, QuizSession.create(DECK), console=Console(out, colour=False, width=72), read=lambda prompt: "1")
    assert "[picture] A, B and C in a ring." in out.getvalue()


def test_csv_keeps_the_picture():
    assert deck_from_csv_text(deck_to_csv_text(DECK), title="Pics", deck_id="pics") == DECK


def test_no_description_gives_the_answer_away():
    for _, deck in load_decks_dir(ROOT / "decks").decks:
        for q in deck.questions:
            if q.image:
                assert not any(c.text.lower() in q.image_alt.lower() for c in q.correct_choices if len(c.text) > 3), q.id
