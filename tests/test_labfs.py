"""Labs with files, manual pages and Tab (tests/fixtures/labs replays the same lines in Python and JavaScript)."""
from __future__ import annotations

import os
import re
import select
import subprocess
import sys
import time

import pytest

from sparkquill.labman import asked_manual, manual
from sparkquill.labs import LabSession, check_lab, load_lab, load_labs_dir

from tests.conftest import ROOT

#: Commands in published labs that get no manual page, with the reason.
NO_PAGE = {"ll": "an alias, which the lab explains", "set": "part of bash; the lab explains it", "mkfs.ext4": "erases a disk, so it is shown, not taught",
           **dict.fromkeys(("die", "while", "foreach", "function", "try", "Get-Double"), "written in the lab, or part of the language")}


def lab(**changes):
    raw = {"schema": "sparkquill.lab/1", "id": "t", "title": "T", "platform": "linux", "shell": "bash", "user": "ada",
           "briefing": "Look.", "objectives": [{"id": "read", "task": "Read it.", "accept": ["cat notes.txt"]}],
           "files": [{"path": "/home/ada/notes.txt", "content": "one\ntwo"}, {"path": "/srv/key", "content": "k", "mode": "600"}], **changes}
    checked, issues = check_lab(raw)
    assert checked, issues
    return checked


def test_files_answer_and_agree_with_each_other():
    s = LabSession.create(lab())
    assert s.run("ls").output == "notes.txt"
    assert s.run("cd /srv").output == "" and s.run("pwd").output == "/srv"
    assert "Permission denied" in s.run("cat key").output
    assert s.run("wc -l ~/notes.txt").output == "2 /home/ada/notes.txt"


def test_an_accepted_command_that_finds_nothing_does_not_count():
    s = LabSession.create(lab())
    s.run("cd /srv")
    wrong = s.run("cat notes.txt")
    assert wrong.completed == [] and "No such file" in wrong.output
    assert s.run("cat /home/ada/notes.txt").completed == ["read"]


def test_the_disk_never_changes():
    s = LabSession.create(lab())
    for line in ("rm notes.txt", "echo x > notes.txt", "touch new", "mv notes.txt b"):
        assert s.run(line).kind == "partial"
    assert s.run("cat notes.txt").output == "one\ntwo"


def test_a_saved_session_keeps_its_folder():
    one = lab()
    s = LabSession.create(one)
    s.run("cd /srv")
    assert LabSession.restore(one, s.to_dict()).run("pwd").output == "/srv"


def test_tab_completes_commands_and_paths_but_not_answers():
    s = LabSession.create(lab(commands=[{"accept": ["uptime"], "output": "up"}]))
    assert s.complete("cat n") == ("cat notes.txt ", [])
    assert s.complete("cat /s") == ("cat /srv/", [])
    assert s.complete("cat notes.txt --secret") == ("cat notes.txt --secret", [])


def test_every_command_in_a_published_lab_has_a_manual_page():
    missing = set()
    for _, found in load_labs_dir(ROOT / "labs").labs:
        if found["shell"] in ("ios", "python", "csharp", "rust", "javascript", "go"):
            continue
        for entry in [*found["objectives"], *found.get("commands", [])]:
            if entry.get("match") == "regex":
                continue
            words = entry["accept"][0].split()
            word = words[1] if words[0] == "sudo" and len(words) > 1 else words[0]
            if not re.fullmatch(r"[A-Za-z][\w.-]*", word):
                continue  # a script, a variable or an expression
            if not manual(found["shell"], word) and not asked_manual(found["shell"], entry["accept"][0]):
                missing.add((found["shell"], word))
    assert {m for m in missing if m[1] not in NO_PAGE} == set()


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
def test_tab_in_a_real_terminal():
    pytest.importorskip("readline")
    import pty
    fd, theirs = pty.openpty()
    env = {**os.environ, "TERM": "xterm", "NO_COLOR": "1", "PYTHONPATH": str(ROOT / "src")}
    player = subprocess.Popen([sys.executable, "-m", "sparkquill", "lab", "bash-basics", "--no-xp"],
                              stdin=theirs, stdout=theirs, stderr=theirs, env=env, cwd=ROOT, start_new_session=True)
    os.close(theirs)
    seen = b""

    def until(text: bytes):
        """Read up to and including ``text``. What came after it stays for the next call."""
        nonlocal seen
        end = time.monotonic() + 20
        while text not in seen:
            ready = select.select([fd], [], [], max(0, end - time.monotonic()))[0]
            assert ready, f"{text!r} did not come: {seen.decode(errors='replace')}"
            try:
                seen += os.read(fd, 4096)
            except OSError:  # the program ended: show what it said
                pytest.fail(f"sparkquill lab stopped before {text!r}:\n{seen.decode(errors='replace')}")
        seen = seen.split(text, 1)[1]

    try:
        until(b"open the terminal")
        os.write(fd, b"\n")
        until(b"$ ")
        os.write(fd, b"cat no\t")
        until(b"tes.txt")
        os.write(fd, b"\n")
        until(b"TODO")
        until(b"$ ")
        os.write(fd, b"exit\n")
        until(b"hints used")
        assert player.wait(20) in (0, 1)
    finally:
        player.kill()
        player.wait()
        os.close(fd)


def test_labs_with_files_load():
    assert load_lab(ROOT / "labs" / "bash-basics.json")["files"]
