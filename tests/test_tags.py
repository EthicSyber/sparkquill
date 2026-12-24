"""Tags: what each one means, and what the published content must carry."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from sparkquill.academy import load_academy
from sparkquill.cli import run
from sparkquill.files import load_decks_dir
from sparkquill.labs import load_labs_dir
from sparkquill.tags import EXAMS, SYSTEMS, TAGS, describe_tag, exam_names, has_tag, sort_tags

ROOT = Path(__file__).resolve().parent.parent
DECKS = [d for _, d in load_decks_dir(ROOT / "decks").decks]
LABS = [lab for _, lab in load_labs_dir(ROOT / "labs").labs]
ACADEMY = load_academy(ROOT / "academy").academy
PLATFORM_TAG = {"cisco": "cisco-ios", "linux": "linux", "windows": "windows", "macos": "macos"}
#: Names of exams and of the companies behind them. They belong in tags, not in titles.
EXAM_NAME = re.compile(r"\b(CCNA|CCNP|CompTIA|EC-Council|OffSec|INE|eJPT|CEH|OSCP|CPENT|[A-Z]{2}0-\d{3})\b|(Security|CySA|PenTest|SecAI)\+")


def groups(tags) -> set[str]:
    return {describe_tag(t)["group"] for t in tags}


def test_sorting():
    assert sort_tags(["ospf", "ccna", "cisco-ios", "routing", "networking"]) == ["routing", "cisco-ios", "ccna", "ospf"]
    assert sort_tags(["networking", "ccna"]) == ["networking", "ccna"]
    assert has_tag(["routing"], "networking") and not has_tag(["networking"], "routing")
    assert exam_names(["routing", "ccna"]) == ["Cisco CCNA (200-301)"]
    assert describe_tag("my-own") == {"group": "topic", "label": "#my-own"}


def test_every_tag_is_one_the_formats_accept():
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,29}", t) for t in TAGS)


@pytest.mark.parametrize("deck", [d for d in DECKS if d.id != "computing-trivia"], ids=lambda d: d.id)
def test_a_deck_is_named_for_its_subject_and_tagged(deck):
    assert not EXAM_NAME.search(deck.title), "name the subject, and tag the exam"
    assert "area" in groups(deck.tags)


def test_a_deck_with_a_mock_exam_names_the_exam():
    assert all(len(exam_names(d.tags)) == 1 for d in DECKS if d.exam)


@pytest.mark.parametrize("lab", LABS, ids=lambda lab: lab["id"])
def test_a_lab_is_named_for_its_subject_and_tagged(lab):
    assert not EXAM_NAME.search(lab["title"]), "name the subject, and tag the exam"
    assert "area" in groups(lab["tags"])
    systems = [t for t in lab["tags"] if t in SYSTEMS]
    expected = PLATFORM_TAG.get(lab["platform"])
    assert expected in systems if expected else not systems


def test_academy_sections_and_networking_guides_are_tagged():
    for section in [*ACADEMY.tracks, *ACADEMY.shelves]:
        assert "area" in groups(section.tags), section.id
    for page in ACADEMY.section("networking-reference"):
        assert {"area", "exam"} <= groups(page.tags), page.key


def test_every_exam_and_system_is_used():
    used = {t for d in DECKS for t in d.tags} | {t for lab in LABS for t in lab["tags"]}
    assert set(EXAMS) | set(SYSTEMS) <= used


def test_list_and_labs_by_tag(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert run(["list", "--tag", "CCNA", "--tag", "routing", "--json"]) == 0
    found = json.loads(capsys.readouterr().out)
    assert {"ccna-routing", "ccna-mixed-expert"} == {d["id"] for d in found}
    assert run(["labs", "--tag", "ccnp", "--json"]) == 0
    assert all("ccnp" in lab["tags"] for lab in json.loads(capsys.readouterr().out))
    assert run(["list", "--tag", "no-such-tag"]) == 1
    assert "No decks have that tag." in capsys.readouterr().out
    assert run(["info", "ccna-routing"]) == 0
    out = capsys.readouterr().out
    assert "Area: Routing\n" in out and "System: Cisco IOS\n" in out and "Exam: Cisco CCNA (200-301)\n" in out
