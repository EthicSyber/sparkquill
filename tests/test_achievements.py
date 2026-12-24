"""Achievements: the format, what they may name, and that nothing on the site is left without one."""
from __future__ import annotations

import copy
import json

import pytest

from sparkquill.achievements import Subjects, check_achievements, load_achievements_dir, load_set, reached_in_terminal, validate_set
from sparkquill.build import Project, achievement_index, check_academy, check_labs
from sparkquill.cli import run as main
from sparkquill.errors import AchievementsError
from sparkquill.files import load_decks_dir
from sparkquill.gamify import load_profile, new_profile, record_achievements
from sparkquill.tags import EXAMS

from .conftest import ROOT

SETS = load_achievements_dir(ROOT / "achievements")
#: Tracks that are still being written. They get their root for the whole track with the last lesson: one unlocked early would stay.
GROWING: set[str] = {"c-full-scale", "compilers", "csharp-full-scale", "databases-full-scale", "django", "javascript-full-scale", "python-full-scale", "rust-full-scale"}
SMALL = {"schema": "sparkquill.achievements/1", "id": "net", "title": "Net", "mark": "NET", "group": "labs", "order": 1,
         "achievements": [{"id": "one", "name": "One", "tier": "foothold", "about": "You did it.", "needs": {"labs": ["l1"]}}]}
SUBJECTS = Subjects(
    lessons={"t/a": ("A", "academy/t/a.html"), "t/b": ("B", "academy/t/b.html")}, tracks={"t": ("Track", ["t/a", "t/b"])},
    labs={"l1": "Lab one"}, decks={"d": ("Deck", 12), "big": ("Big", 90)}, sql={"s": "Rows"}, data={"f": ("File", ["q1", "q2"])},
    speedruns={"git": ("Git", 16)},
    exams={"x": {"name": "X", "domains": [{"id": "1", "title": "Asked", "weight": 100, "topics": [{"id": "1.1", "title": "T"}, {"id": "1.2", "title": "U"}]},
                                          {"id": "base", "title": "Old", "topics": [{"id": "b.1", "title": "V"}]}]}})


@pytest.fixture(scope="module")
def site():
    project = Project(ROOT)
    decks = [d for _, d in load_decks_dir(project.decks).decks]
    labs = check_labs(project)[1]
    academy = check_academy(project, decks, labs)[1].academy
    problems, index = achievement_index(project, decks, labs, academy)
    return problems, index, academy, labs


def checks_of(tmp_path, needs):
    data = copy.deepcopy(SMALL)
    data["achievements"][0]["needs"] = needs
    (tmp_path / "net.json").write_text(json.dumps(data), encoding="utf-8")
    problems, index = check_achievements(tmp_path, SUBJECTS)
    return problems or index["sets"][0]["achievements"][0]["checks"]


def test_everything_on_the_site_counts_for_an_achievement(site):
    problems, index, academy, labs = site
    assert problems == []
    entries = [(s, a) for s in index["sets"] for a in s["achievements"]]
    used = {kind: {k for _, a in entries if a["tier"] != "root" or kind != "lesson" for c in a["checks"] if c["type"] == kind for k in c["keys"]}
            for kind in ("lesson", "lab")}
    sets = {s["id"]: s for s in SETS}
    for track in academy.tracks:
        assert track.id in sets, f"add achievements/{track.id}.json"
        assert sets[track.id]["group"] == "academy" and sets[track.id]["order"] == track.order
        roots = [a for a in sets[track.id]["achievements"] if a["tier"] == "root" and a["needs"].get("track") == track.id]
        assert bool(roots) != (track.id in GROWING), f"{track.id} needs a root for the whole track, once it is all written"
        missing = [page.key for page in track.lessons if not page.outline and page.key not in used["lesson"]]
        assert missing == [], "these lessons count for no achievement besides the whole track"
    assert [lab["id"] for lab in labs if lab["id"] not in used["lab"]] == [], "these labs count for no achievement"
    exams = {p.stem for p in (ROOT / "exams").glob("*.json")}
    assert exams == {a["needs"]["exam"]["id"] for s in SETS for a in s["achievements"] if "exam" in a["needs"]}


def test_names_are_not_certifications():
    names = [short.lower() for short, _ in EXAMS.values()]
    for s in SETS:
        for a in s["achievements"]:
            words = f" {a['name']} {a['about']} ".lower()
            assert not any(f" {n} " in words for n in names), a["name"]
            assert a["about"].endswith("."), a["name"]


def test_needs_become_checks(tmp_path):
    assert checks_of(tmp_path, {"track": "t", "lessons": ["t/a"], "labs": ["l1"]}) == [
        {"type": "lesson", "keys": ["t/a", "t/b"], "text": "Finish every lesson of Track", "url": "academy/t/index.html"},
        {"type": "lesson", "keys": ["t/a"], "text": "A", "url": "academy/t/a.html"},
        {"type": "lab", "keys": ["l1"], "text": "Lab: Lab one", "url": "terminal.html?lab=l1"}]
    small, big = checks_of(tmp_path, {"quizzes": {"d": 80, "big": 90}})
    assert (small["least"], big["least"], big["value"]) == (12, 20, 90) and small["url"] == "play.html?deck=d"
    assert checks_of(tmp_path, {"exam": {"id": "x", "level": 2}})[0]["keys"] == ["x/1.1", "x/1.2"]  # no background topics
    assert checks_of(tmp_path, {"exam": {"id": "x", "level": 1, "domain": "base"}})[0]["keys"] == ["x/b.1"]
    assert checks_of(tmp_path, {"topics": {"x/1.1": 3}})[0]["text"] == "Mastered: T"
    assert checks_of(tmp_path, {"data": ["f"]})[0]["keys"] == ["f/q1", "f/q2"]
    assert checks_of(tmp_path, {"speedruns": ["git"], "sql": ["s"], "totals": {"labs": 5}})[1]["value"] == 16


@pytest.mark.parametrize("needs", [{"lessons": ["t/z"]}, {"track": "z"}, {"labs": ["z"]}, {"quizzes": {"z": 80}}, {"topics": {"x/9": 1}},
                                   {"exam": {"id": "z", "level": 1}}, {"exam": {"id": "x", "level": 1, "domain": "9"}}, {"sql": ["z"]},
                                   {"data": ["z"]}, {"speedruns": ["z"]}, {"actions": ["z"]}])
def test_a_name_that_does_not_exist_is_a_problem(tmp_path, needs):
    [problem] = checks_of(tmp_path, needs)
    assert "doesn't exist" in problem and problem.startswith("achievements/net.json: one names")


def test_the_format_is_strict(tmp_path):
    assert validate_set(SMALL) == [] and validate_set([])[0]["path"] == "$"
    first = "achievements[0]"
    for path, change in [("extra", {"extra": 1}), ("schema", {"schema": "x"}), ("id", {"id": "Net"}), ("mark", {"mark": "LONGER"}),
                         ("group", {"group": "x"}), ("order", {"order": -1}), ("achievements", {"achievements": []})]:
        assert [i["path"] for i in validate_set({**SMALL, **change})] == [path]
    for path, change in [("id", {"id": "A b"}), ("name", {"name": " x"}), ("about", {"about": "x" * 161}), ("tier", {"tier": "gold"}), ("needs", {"needs": {}}),
                         ("how", {"how": "x"}), ("needs.labs", {"needs": {"labs": ["a", "a"]}}), ("needs.quizzes", {"needs": {"quizzes": {"d": 101}}}),
                         ("needs.exam", {"needs": {"exam": {"id": "x", "level": 4}}}), ("needs.totals.xp", {"needs": {"totals": {"xp": 5}}}),
                         ("needs.track", {"needs": {"track": 5}}), ("needs.luck", {"needs": {"luck": 1}})]:
        data = {**SMALL, "achievements": [{**SMALL["achievements"][0], **change}]}
        assert [i["path"] for i in validate_set(data)] == [f"{first}.{path}"]
    double = {**SMALL, "achievements": SMALL["achievements"] * 2}
    assert "duplicate id" in validate_set(double)[0]["message"]
    (tmp_path / "other.json").write_text(json.dumps(SMALL), encoding="utf-8")
    with pytest.raises(AchievementsError) as err:
        load_set(tmp_path / "other.json")
    assert err.value.issues[0]["path"] == "id"
    (tmp_path / "other.json").write_text(json.dumps({**SMALL, "id": "other"}), encoding="utf-8")
    (tmp_path / "net.json").write_text(json.dumps(SMALL), encoding="utf-8")
    (tmp_path / "notes.txt").write_text("", encoding="utf-8")
    problems = check_achievements(tmp_path, SUBJECTS)[0]
    assert any("only <set>.json" in p for p in problems) and any("also the name of" in p for p in problems)
    assert check_achievements(tmp_path / "nowhere", SUBJECTS)[0] == []


def test_the_terminal_unlocks_what_it_can_judge():
    profile = {**new_profile(), "cleared": ["linux-pipes-and-text"], "lessons": ["kql-hunting/k02-the-stolen-account"]}
    got = reached_in_terminal(SETS, profile)
    assert got == {"linux-labs/grep-operator": 15, "kql-hunting/impossible-travel": 15}
    profile, award = record_achievements(profile, got, "2026-12-24")
    assert award["xp"] == 30 and reached_in_terminal(SETS, profile) == {}


def test_commands(capsys):
    assert main(["achievements"]) == 0 and "linux-labs" in capsys.readouterr().out
    assert main(["achievements", "linux-labs"]) == 0 and "☆ Grep operator" in capsys.readouterr().out
    assert main(["achievements", "linux-labs", "--json"]) == 0 and json.loads(capsys.readouterr().out)[0]["id"] == "linux-labs"
    assert main(["achievements", "nope"]) == 1
    assert load_profile()["achievements"] == {}
