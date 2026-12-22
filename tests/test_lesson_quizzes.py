"""Lesson quizzes: one deck per Academy track, with questions filed under each lesson's title."""
from __future__ import annotations

import json
from collections import Counter

import pytest

from sparkquill.academy import load_academy, render_site_pages

from .conftest import ROOT

DECKS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "decks").glob("*.json")}
LABS = [p.stem for p in (ROOT / "labs").glob("*.json")]
ACADEMY = load_academy(ROOT / "academy", deck_ids=list(DECKS), lab_ids=LABS).academy
TRACKS = ACADEMY.tracks


def test_every_track_has_its_own_lesson_quiz():
    for track in TRACKS:
        assert track.quiz == f"{track.id}-quiz", track.id
        deck = DECKS[track.quiz]
        assert "lesson-quiz" in deck["tags"] and "academy" in deck["tags"]
        assert deck["title"].endswith(": lesson quiz")


@pytest.mark.parametrize("track", TRACKS, ids=lambda t: t.id)
def test_every_written_lesson_has_questions_and_every_question_a_lesson(track):
    counts = Counter(q.get("category") for q in DECKS[track.quiz]["questions"])
    written = {lesson.title for lesson in track.lessons if not lesson.outline}
    missing = sorted(title for title in written if counts[title] < 2)
    assert not missing, f"{track.quiz} needs at least 2 questions for: {missing}"
    strays = sorted(set(counts) - written)
    assert not strays, f"{track.quiz} has questions for no written lesson: {strays}"


@pytest.mark.parametrize("track", TRACKS, ids=lambda t: t.id)
def test_lesson_quiz_answers_are_not_given_away(track):
    """Shuffling hides the position, but the right answer shouldn't usually be the longest choice either."""
    questions = DECKS[track.quiz]["questions"]
    longest = 0
    for q in questions:
        assert q["type"] == "multiple-choice" and len(q["choices"]) == 4 and q.get("explanation")
        sizes = {c["id"]: len(c["text"]) for c in q["choices"]}
        others = sorted(v for k, v in sizes.items() if k != q["answer"])
        longest += sizes[q["answer"]] > others[-1] * 1.15
    assert longest <= max(3, len(questions) // 3), f"{longest} of {len(questions)} answers are clearly the longest"


def test_lesson_pages_link_to_their_own_questions():
    template = (ROOT / "web" / "academy.html").read_text(encoding="utf-8")
    categories = {d: {q.get("category") for q in deck["questions"]} for d, deck in DECKS.items()}
    pages, problems = render_site_pages(ACADEMY, template, deck_titles={d: deck["title"] for d, deck in DECKS.items()},
                                        lab_titles={lab: lab for lab in LABS}, deck_categories=categories)
    assert not problems
    page = pages["academy/sql-foundations/s03-sales-report.html"]
    assert 'href="../../play.html?deck=sql-foundations-quiz&amp;category=S3%3A%20The%20monthly%20sales%20report"' in page
    assert "Quiz on this lesson" in page
    index = pages["academy/sql-foundations/index.html"]
    assert 'href="../../play.html?deck=sql-foundations-quiz"' in index


def test_a_lesson_without_questions_has_no_quiz_link():
    """A new outline has no questions yet, so its page mustn't offer a quiz."""
    template = (ROOT / "web" / "academy.html").read_text(encoding="utf-8")
    title = "S3: The monthly sales report"
    categories = {d: {q.get("category") for q in deck["questions"]} - {title} for d, deck in DECKS.items()}
    pages, _ = render_site_pages(ACADEMY, template, deck_titles={d: deck["title"] for d, deck in DECKS.items()},
                                 lab_titles={lab: lab for lab in LABS}, deck_categories=categories)
    assert "Quiz on this lesson" not in pages["academy/sql-foundations/s03-sales-report.html"]
    assert "Quiz on this lesson" in pages["academy/sql-foundations/s04-auth-log-hunt.html"]


def test_a_quiz_must_name_a_real_deck(tmp_path):
    track = tmp_path / "academy" / "tracks" / "demo"
    track.mkdir(parents=True)
    (track / "_track.md").write_text("---\ntitle: Demo\nsummary: S.\nschool: T\nquiz: nope\n---\n", encoding="utf-8")
    report = load_academy(tmp_path / "academy", deck_ids=["csharp"], lab_ids=[])
    assert any("no deck with id 'nope'" in p for p in report.problems)
