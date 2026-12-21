"""XP, ranks, badges, streaks and the profile file."""
from __future__ import annotations

import json

import pytest

from sparkquill.cli import run
from sparkquill.errors import ErrorCode, InvalidArgumentError, StorageError
from sparkquill.gamify import (BADGES, badge_info, lab_xp, load_profile, new_profile, normalise_profile, profile_path,
                               rank, record_lab, record_lesson, record_quiz, save_profile)

from .conftest import FIXTURES

FIX = json.loads((FIXTURES / "gamify.json").read_text(encoding="utf-8"))


def test_recorded_run_matches_the_fixture():
    profile = new_profile()
    for step in FIX["steps"]:
        kind, *args = step["event"]
        if kind == "lab":
            name, results, seconds, today = args
            profile, award = record_lab(profile, FIX["labs"][name], results, seconds, today)
        elif kind == "lesson":
            profile, award = record_lesson(profile, *args)
        else:
            profile, award = record_quiz(profile, *args)
        assert award == step["award"], step["event"]
        assert profile == step["profile"], step["event"]


def test_lessons_earn_xp_once_and_badges():
    p, award = record_lesson(new_profile(), "docs/getting-started", "2026-12-20")
    assert award["xp"] == 10 and award["badges"] == ["first-lesson"] and p["lessons"] == ["docs/getting-started"]
    p, again = record_lesson(p, "docs/getting-started", "2026-12-20")
    assert again["xp"] == 0 and again["replay"] and p["xp"] == 10
    for bad in ("", "nope", "A/b", "a/b/c", "a/" + "x" * 70, 5):
        with pytest.raises(InvalidArgumentError):
            record_lesson(new_profile(), bad, "2026-12-20")


def test_normalise_and_ranks_match_the_fixture():
    for case in FIX["normalise"]:
        assert normalise_profile(case["raw"]) == case["profile"]
    for case in FIX["ranks"]:
        assert rank(case["xp"]) == case["rank"]


def test_replays_earn_a_quarter():
    lab = {"id": "x", "shell": "bash", "platform": "linux", "difficulty": "expert"}
    res = {"done": 4, "total": 4, "complete": True, "hints": 0, "misses": 0}
    first = lab_xp(lab, res)
    assert first["xp"] == 4 * 25 + 50 + 20 + 15
    assert lab_xp(lab, res, replay=True)["xp"] == first["xp"] * 25 // 100


def test_recording_is_pure():
    before = new_profile()
    snapshot = json.loads(json.dumps(before))
    record_quiz(before, 3, 3, "2026-12-20")
    assert before == snapshot


def test_badge_info():
    assert badge_info(BADGES[0][0])["name"] == BADGES[0][1]
    with pytest.raises(InvalidArgumentError):
        badge_info("nope")


def test_profile_file_round_trip(tmp_path):
    path = tmp_path / "p.json"
    assert load_profile(path) == new_profile()
    profile, _ = record_quiz(None, 5, 5, "2026-12-20")
    save_profile(profile, path)
    assert load_profile(path) == profile
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(StorageError) as info:
        load_profile(path)
    assert info.value.code is ErrorCode.STORAGE_CORRUPT and "--reset" in info.value.hint


def test_profile_command(capsys):
    assert run(["profile", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == new_profile()
    save_profile(record_quiz(None, 10, 10, "2026-12-20")[0])
    assert run(["profile"]) == 0
    out = capsys.readouterr().out
    assert "Newbie" in out and "Flawless" in out and str(profile_path()) in out
    assert run(["profile", "--reset"]) == 0
    assert load_profile() == new_profile()


def test_broken_profile_only_warns(monkeypatch, capsys):
    profile_path().parent.mkdir(parents=True, exist_ok=True)
    profile_path().write_text("nope", encoding="utf-8")
    answers = iter(["", "pwd", "exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    assert run(["lab", "bash-basics", "--no-timer"]) == 0
    assert "XP not saved" in capsys.readouterr().err
    assert run(["profile"]) == 1


def test_clearing_a_code_lab_in_the_terminal_earns_xp(monkeypatch, capsys):
    from sparkquill.labs import load_lab
    from .conftest import ROOT
    lab = load_lab(ROOT / "labs" / "python-repl-basics.json")
    lines = [""] + [o["hint"] if o.get("match") == "regex" else o["accept"][0] for o in lab["objectives"]]
    answers = iter(lines)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    assert run(["lab", "python-repl-basics"]) == 0
    out = capsys.readouterr().out
    assert "LAB COMPLETE" in out and "+155 XP" in out and "BADGE UNLOCKED" in out
    profile = load_profile()
    assert profile["cleared"] == ["python-repl-basics"] and profile["shells"] == ["python"]
    answers = iter(["", "exit"])
    assert run(["lab", "python-repl-basics", "--no-xp"]) == 0
    assert load_profile() == profile


def test_a_bad_day_counts_as_today():
    # Kept out of fixtures/gamify.json on purpose: the fixture must not depend on the date it runs.
    from datetime import date

    from sparkquill.gamify import record_quiz
    for bad in ("not-a-day", "2026-02-30", "", None):
        profile, _ = record_quiz(new_profile(), 5, 5, bad)
        assert profile["streak"]["last"] == date.today().isoformat() and profile["streak"]["days"] == 1
