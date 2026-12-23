"""Terminal Lab: validation, the simulated shell, the terminal runner, the CLI and the build."""
import io
import json

import pytest

from sparkquill.cli import run
from sparkquill.errors import ErrorCode, LabStateError, LabValidationError
from sparkquill.labs import (COMMON_COMMANDS, IOS_EXEC_MODES, IOS_SUBMODES, LAB_KEYS, LAB_LIMITS, PLATFORMS, SHELLS, LabSession, build_lab_catalog,
                             check_lab,
                             load_lab, load_labs_dir, prompt, validate_lab)
from sparkquill.tui import Console, run_lab
from tests.conftest import ROOT

FIX = ROOT / "tests" / "fixtures" / "labs"
EXPECTED = json.loads((FIX / "expected.json").read_text(encoding="utf-8"))
LABS = sorted((ROOT / "labs").glob("*.json"))


@pytest.mark.parametrize("path", sorted((FIX / "invalid").glob("*.json")), ids=lambda p: p.stem)
def test_invalid_fixtures_match_expected(path):
    lab, issues = check_lab(json.loads(path.read_text(encoding="utf-8")))
    assert lab is None and issues == EXPECTED[f"invalid/{path.stem}"]


@pytest.mark.parametrize("path", sorted((FIX / "valid").glob("*.json")), ids=lambda p: p.stem)
def test_valid_fixtures_normalise(path):
    assert validate_lab(json.loads(path.read_text(encoding="utf-8"))) == EXPECTED[f"valid/{path.stem}"]


def test_fixtures_are_current():
    import subprocess
    import sys
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_fixtures.py"), "--check"], capture_output=True)
    assert done.returncode == 0, done.stdout.decode()


def test_simulated_shell_matches_the_recorded_runs():
    sim = json.loads((FIX / "sim.json").read_text(encoding="utf-8"))
    assert {k: sorted(v) for k, v in COMMON_COMMANDS.items()} == sim["commonCommands"]
    assert [list(m) for m in IOS_SUBMODES] == sim["iosSubmodes"]
    for recorded in sim["runs"]:
        session = LabSession.create(EXPECTED[recorded["lab"]])
        assert session.prompt == recorded["steps"][0]["prompt"]
        for step in recorded["steps"][1:]:
            assert session.run(step["input"]).to_dict() == step["reply"], step["input"]
            assert session.prompt == step["prompt"] and session.done == step["done"]
            assert session.state["hints"] == step["hints"] and session.state["misses"] == step["misses"]


def test_tab_completion_matches_the_recorded_cases():
    for tab in json.loads((FIX / "sim.json").read_text(encoding="utf-8"))["tabs"]:
        session = LabSession.create(EXPECTED[tab["lab"]])
        for line in tab["before"]:
            session.run(line)
        assert session.complete(tab["line"]) == (tab["result"], tab["choices"]), tab["line"]


def test_schema_file_lists_every_field():
    schema = json.loads((ROOT / "schema" / "lab.schema.json").read_text(encoding="utf-8"))
    assert tuple(schema["properties"]) == LAB_KEYS
    assert schema["properties"]["timeLimit"]["maximum"] == LAB_LIMITS["maxTimeLimit"]


def test_validate_raises_with_every_issue():
    with pytest.raises(LabValidationError) as info:
        validate_lab({"schema": "sparkquill.lab/1"})
    assert info.value.code == ErrorCode.LAB_INVALID and len(info.value.issues) >= 5
    assert "title: is required" in info.value.user_message


def test_session_timeout_restore_and_results():
    lab = EXPECTED["valid/bash"]
    s = LabSession.create(lab)
    assert s.time_limit == 120 and LabSession.create(lab, timed=False).time_limit is None
    s.run("ps aux")
    again = LabSession.restore(lab, s.to_dict())
    assert again.done == ["procs"]
    s.expire()
    assert s.is_over and s.results()["timedOut"]
    with pytest.raises(LabStateError):
        s.run("ls")
    for bad in (None, {**again.to_dict(), "labId": "x"}, {**again.to_dict(), "done": ["nope"]}, {**again.to_dict(), "hints": -1}):
        with pytest.raises(LabStateError):
            LabSession.restore(lab, bad)


def test_root_gets_a_hash_prompt():
    assert prompt({"shell": "bash", "platform": "linux", "user": "root"}, "/root") == "root@sparkbox:/root# "


def walk_to(session, mode):
    """Type the IOS commands a learner would use to reach an EXEC or global config mode."""
    steps = {("config", "#"): "end", ("config", ">"): "end", ("#", ">"): "disable", (">", "#"): "enable",
             (">", "(config)#"): "enable", ("#", "(config)#"): "configure terminal"}
    for _ in range(3):
        here = session.state["cwd"]
        if here == mode or mode not in (">", "#", "(config)#"):
            return
        if mode == "(config)#" and here not in IOS_EXEC_MODES:
            return  # a global command typed in a sub-mode runs in (config)#
        session.run(steps[("config" if here not in IOS_EXEC_MODES else here, mode)])


@pytest.mark.parametrize("path", LABS, ids=lambda p: p.stem)
def test_published_labs_can_be_finished(path):
    lab = load_lab(path)
    session = LabSession.create(lab)
    for obj in lab["objectives"]:
        if lab["shell"] == "ios" and "in" in obj:
            walk_to(session, obj["in"])
        if obj.get("match") == "regex":
            assert obj.get("hint") and (obj.get("output") or obj.get("explanation") or lab.get("files")), \
                f"{obj['id']}: regex objectives need a hint, and an output, an explanation or files"
            continue
        for accepted in obj["accept"][1:] if lab.get("files") or lab.get("config") else []:  # every other way works too
            other = LabSession.restore(lab, session.to_dict())
            assert other.run(accepted).completed == [obj["id"]], accepted
        reply = session.run(obj["accept"][0])
        assert reply.completed == [obj["id"]], obj["accept"][0]
        assert reply.output or obj.get("cwd") or obj.get("explanation"), f"{obj['id']}: prints, moves or explains"


def test_published_labs_cover_every_shell():
    report = load_labs_dir(ROOT / "labs")
    assert not report.errors
    assert {lab["shell"] for _, lab in report.labs} == set(SHELLS)
    catalog = build_lab_catalog([lab for _, lab in report.labs])
    assert [entry["platform"] for entry in catalog["labs"]] == sorted(
        (entry["platform"] for entry in catalog["labs"]), key=list(PLATFORMS).index)


def test_labs_folder_refuses_strays(tmp_path):
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    (tmp_path / "wrong-name.json").write_text(json.dumps(EXPECTED["valid/minimal"]), encoding="utf-8")
    report = load_labs_dir(tmp_path)
    assert len(report.errors) == 2 and not report.labs


class FakeTime:
    """A clock the test moves: each line typed can jump time forward."""

    def __init__(self, script):
        self.now = 0.0
        self.script = iter(script)
        self.prompts = []

    def clock(self):
        return self.now

    def read(self, prompt):
        self.prompts.append(prompt)
        line, self.now = next(self.script)
        return line


def test_run_lab_in_the_terminal_to_the_end():
    lab = load_lab(ROOT / "labs" / "bash-basics.json")
    lines = ["", "pwd", "ls -la", "nonsense", "cat notes.txt", "cd /var/log", "ls", "tail -n 5 auth.log",
             "grep -c 'Failed password' auth.log"]
    fake = FakeTime([(line, i * 5.0) for i, line in enumerate(lines)])
    out = io.StringIO()
    result = run_lab(LabSession.create(lab), console=Console(out, colour=False, width=90), read=fake.read, clock=fake.clock)
    text = out.getvalue()
    assert result["complete"] and result["seconds"] == 40
    assert "BRIEFING" in text and "OBJECTIVE COMPLETE" in text and "ROOT ACCESS" in text
    assert "bash: nonsense: command not found" in text


def test_run_lab_times_out():
    lab = validate_lab({**EXPECTED["valid/bash"]})
    fake = FakeTime([("", 0.0), ("ps aux", 10.0), ("ss -tulpn", 500.0)])
    out = io.StringIO()
    result = run_lab(LabSession.create(lab), console=Console(out, colour=False), read=fake.read, clock=fake.clock)
    assert result["timedOut"] and result["done"] == 1
    assert "TIME UP" in out.getvalue() and "Show listening sockets with processes.  →  ss -tulpn" in out.getvalue()
    assert fake.prompts[1:] == ["[02:00] analyst@web01:~$ ", "[01:50] analyst@web01:~$ "]


def test_cli_lists_and_plays_labs(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)  # built-in labs are found outside the repo
    assert run(["labs"]) == 0
    assert "linux-incident-triage" in capsys.readouterr().out
    assert run(["labs", "--json"]) == 0
    assert {lab["shell"] for lab in json.loads(capsys.readouterr().out)} == set(SHELLS)
    lines = iter(["", "exit"])
    monkeypatch.setattr("builtins.input", lambda _="": next(lines))
    assert run(["lab", "cmd-basics", "--no-timer"]) == 0
    assert "LAB CLOSED" in capsys.readouterr().out
    assert run(["lab", "no-such-lab"]) == 1
    assert "SQ_LAB_NOT_FOUND" in capsys.readouterr().err


def test_cli_validates_labs(capsys):
    assert run(["validate", str(ROOT / "labs"), str(ROOT / "labs" / "bash-basics.json")]) == 0
    assert "lab, 7 objectives" in capsys.readouterr().out
    assert run(["validate", str(FIX / "invalid" / "wrong-schema.json")]) == 1


def test_build_publishes_labs(tmp_path, capsys):
    assert run(["build", "--root", str(ROOT), "--out", str(tmp_path / "site")]) == 0
    site = tmp_path / "site"
    index = json.loads((site / "labs" / "index.json").read_text(encoding="utf-8"))
    assert index["schema"] == "sparkquill.labs/1" and len(index["labs"]) == len(LABS)
    assert (site / "schema" / "lab.schema.json").is_file() and (site / "terminal.html").is_file()
    info = json.loads((site / "build-info.json").read_text(encoding="utf-8"))
    assert info["labs"] == len(LABS) and "labs/bash-basics.json" in info["files"]


def test_check_reports_a_broken_lab(tmp_path, capsys):
    import shutil
    root = tmp_path / "proj"
    for name in ("web", "decks", "labs", "schema"):
        shutil.copytree(ROOT / name, root / name)
    for name in ("pyproject.toml", "package.json"):
        shutil.copy2(ROOT / name, root / name)
    (root / "labs" / "bash-basics.json").write_text('{"schema": "sparkquill.lab/1"}', encoding="utf-8")
    assert run(["check", "--root", str(root)]) == 1
    assert "labs/bash-basics.json" in capsys.readouterr().out
