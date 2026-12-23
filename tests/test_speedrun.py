"""The speed-run ladders: the shipped file, and what the validator refuses."""
from __future__ import annotations

import copy
import json

import pytest

from sparkquill.errors import SpeedrunError
from sparkquill.speedrun import check_ladders, load_ladders, validate_ladders

from .conftest import ROOT

LADDERS = ROOT / "web/assets/speedrun/ladders.json"


def _ladder(**changes):
    rungs = [{"level": n, "task": f"task {n}", "accept": [f"cmd {n}"], "note": "why"} for n in (1, 2, 3, 4)]
    return {"id": "demo", "title": "Demo", "description": "A demo.", "shell": "bash", "prompt": "$", "rungs": rungs, **changes}


def _paths(*ladders):
    return [i["path"] for i in validate_ladders({"format": "sparkquill.speedrun/1", "ladders": list(ladders)})]


def test_the_shipped_ladders_are_fine():
    data = load_ladders(LADDERS)
    assert len(data["ladders"]) >= 6
    for ladder in data["ladders"]:
        assert [r["level"] for r in ladder["rungs"]] == [1] * 4 + [2] * 4 + [3] * 4 + [4] * 4, ladder["id"]
    assert _paths(_ladder()) == []


@pytest.mark.parametrize("change, path", [
    ({"id": "Not a slug"}, "ladders[0].id"), ({"title": " "}, "ladders[0].title"), ({"shell": "fish"}, "ladders[0].shell"),
    ({"caseSensitive": "yes"}, "ladders[0].caseSensitive"), ({"extra": 1}, "ladders[0].extra"), ({"rungs": []}, "ladders[0].rungs"),
])
def test_ladder_problems(change, path):
    assert _paths(_ladder(**change)) == [path]


@pytest.mark.parametrize("change, path", [
    ({"level": 1}, "level"), ({"level": True}, "level"), ({"task": ""}, "task"), ({"note": None}, "note"), ({"accept": []}, "accept"),
    ({"accept": ["a\nb"]}, "accept"), ({"accept": ["a", "a "]}, "accept"), ({"accept": ["cmd 1"]}, "accept"), ({"match": "regex"}, "match"),
    ({"hint": "x"}, "hint"), ({"prompt": ""}, "prompt"),
])
def test_rung_problems(change, path):
    ladder = copy.deepcopy(_ladder())
    ladder["rungs"][2].update(change)
    assert f"ladders[0].rungs[2].{path}" in _paths(ladder)


def test_two_ladders_need_two_ids():
    assert _paths(_ladder(), _ladder()) == ["ladders[1].id"]


def test_broken_files_are_reported(tmp_path):
    path = tmp_path / "ladders.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(SpeedrunError) as info:
        load_ladders(path)
    assert info.value.code.value == "SQ_SPEEDRUN"
    path.write_text(json.dumps({"format": "x", "ladders": 1}), encoding="utf-8")
    assert len(check_ladders(path)) == 2
    assert validate_ladders([]) == [{"path": "$", "message": "must be an object"}]
