"""The website build, the CLI and the terminal quiz."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys

import pytest

from sparkquill import QuizSession, __version__
from sparkquill.build import Project, build, check_project
from sparkquill.cli import run
from sparkquill.errors import BuildError
from sparkquill.tui import Console, parse_choice, play
from tests.conftest import FIXTURES, ROOT


# --- build --------------------------------------------------------------------

def test_real_repository_builds(tmp_path):
    report = build(Project(ROOT), tmp_path / "_site")
    assert (report.decks, report.questions, report.labs) == (148, 11342, 76)
    out = report.out
    index = json.loads((out / "decks/index.json").read_text(encoding="utf-8"))
    assert [d["id"] for d in index["decks"]][:3] == ["ccna-subnetting", "ccna-switching", "ccna-routing"]
    assert (out / "schema/deck.schema.json").is_file() and (out / ".nojekyll").exists()
    info = json.loads((out / "build-info.json").read_text(encoding="utf-8"))
    assert info["version"] == __version__
    for rel, digest in info["files"].items():
        assert hashlib.sha256((out / rel).read_bytes()).hexdigest() == digest


def test_project_fixture_builds_and_rebuilds(project):
    p = Project(project)
    first = build(p)
    second = build(p)  # _site/ is ours, so it may be replaced
    assert first.out == second.out == project / "_site"


def test_every_script_and_style_address_is_stamped(tmp_path):
    out = build(Project(ROOT), tmp_path / "_site").out
    stamps = set()
    pages = [p for p in out.rglob("*.html") if p.name != "404.html"]
    for page in pages:
        found = re.findall(r'(?:src|href)="[^"]*assets/(?:js|css)/[^"?]+([^"]*)"', page.read_text(encoding="utf-8"))
        assert found, page
        stamps.update(found)
    imports = 0
    for script in (out / "assets/js").rglob("*.js"):
        # Static imports, exports from another file, and import() in case one is ever added.
        for path, query in re.findall(r"""(?:from|import)\s*\(?\s*['"](\.{1,2}/[^'"?\n]+\.js)([^'"\n]*)['"]""", script.read_text(encoding="utf-8")):
            assert (script.parent / path).is_file(), (script, path)
            stamps.add(query)
            imports += 1
    assert imports > 100
    assert len(stamps) == 1 and re.fullmatch(r"\?v=[0-9a-f]{12}", stamps.pop())


def test_a_page_names_every_script_it_needs(project):
    out = build(Project(project)).out
    page = (out / "play.html").read_text(encoding="utf-8")
    named = re.findall(r'<link rel="modulepreload" href="([^"?]+)\?v=[0-9a-f]{12}">', page)
    assert len(named) == len(set(named)) > 20
    known = {"assets/js/pages/play.js", *named}
    for name in known:
        text = (out / name).read_text(encoding="utf-8")
        for path in re.findall(r"""^(?:import\s*|(?:import|export)[^'"();]*\bfrom\s*)['"](\.{1,2}/[^'"?]+\.js)""", text, re.MULTILINE):
            assert ((out / name).parent / path).resolve().relative_to(out.resolve()).as_posix() in known, (name, path)
    # What loads later stays out of the list, or every quiz would wait for it.
    assert not known & {"assets/js/core/generate.js", "assets/js/core/math/kit.js", "assets/js/core/math/algebra.js"}
    assert "modulepreload" not in (out / "runner.html").read_text(encoding="utf-8")


def test_the_stamp_changes_with_any_script(project):
    p = Project(project)
    script = project / "web/assets/js/core/errors.js"
    page = project / "_site/about.html"
    build(p)
    first = page.read_text(encoding="utf-8")
    build(p)
    assert page.read_text(encoding="utf-8") == first
    script.write_text(script.read_text(encoding="utf-8") + "\n// changed\n", encoding="utf-8")
    build(p)
    assert page.read_text(encoding="utf-8") != first


def problems_after(project, mutate):
    mutate(project)
    problems, _ = check_project(Project(project))
    with pytest.raises(BuildError):
        build(Project(project))
    return problems


def test_refuses_stray_and_invalid_deck_files(project):
    def mutate(root):
        (root / "decks/notes.txt").write_text("x", encoding="utf-8")
        (root / "decks/old.json").write_text((FIXTURES / "uploads/legacy-ccna.json").read_text(), encoding="utf-8")
        (root / "decks/fixture.json").write_text('{"schema": "sparkquill.deck/1"}', encoding="utf-8")
    problems = problems_after(project, mutate)
    assert any("notes.txt" in p for p in problems)
    assert any("old.json" in p and "is not a SparkQuill deck" in p for p in problems)
    assert any("fixture.json" in p for p in problems)


def test_refuses_unsafe_html_and_js(project):
    def mutate(root):
        page = root / "web/about.html"
        page.write_text(page.read_text(encoding="utf-8").replace("</main>", '<script>alert(1)</script><p style="x"></p></main>'),
                        encoding="utf-8")
        js = root / "web/assets/js/pages/about.js"
        js.write_text(js.read_text(encoding="utf-8") + "\ndocument.body.innerHTML = 'x';\n", encoding="utf-8")
        (root / "web/notes.md").write_text("x", encoding="utf-8")
    problems = problems_after(project, mutate)
    assert any("inline <script>" in p for p in problems)
    assert any("inline style" in p for p in problems)
    assert any("innerHTML" in p or "injection" in p for p in problems)
    assert any("notes.md" in p for p in problems)


def test_404_hashes_are_checked(project):
    def mutate(root):
        page = root / "web/404.html"
        page.write_text(page.read_text(encoding="utf-8").replace("Signal lost</h1>", "Signal lost</h1>", 1)
                        .replace("getElementById('home')", "getElementById( 'home')"), encoding="utf-8")
    problems = problems_after(project, mutate)
    assert any("404.html" in p and "CSP hash" in p for p in problems)


def test_version_drift_is_caught(project):
    def mutate(root):
        pkg = root / "package.json"
        pkg.write_text(pkg.read_text(encoding="utf-8").replace(__version__, "0.0.1"), encoding="utf-8")
    assert any("package.json" in p for p in problems_after(project, mutate))


def test_refuses_to_wipe_unrelated_folders(project, tmp_path):
    precious = tmp_path / "precious"
    precious.mkdir()
    (precious / "keep.txt").write_text("x", encoding="utf-8")
    with pytest.raises(BuildError):
        build(Project(project), precious)
    assert (precious / "keep.txt").exists()
    with pytest.raises(BuildError):
        build(Project(project), project)


# --- CLI ----------------------------------------------------------------------

def test_cli_validate_and_check(monkeypatch, project, capsys):
    monkeypatch.chdir(project)
    monkeypatch.setenv("NO_COLOR", "1")
    assert run(["validate"]) == 0
    assert run(["check"]) == 0
    assert run(["validate", str(FIXTURES / "invalid/bad-type.json"), "--json"]) == 1
    out = capsys.readouterr().out
    assert '"ok": false' in out


def test_cli_new_csv_info(monkeypatch, project, tmp_path, capsys):
    monkeypatch.chdir(project)
    monkeypatch.setenv("NO_COLOR", "1")
    assert run(["new", "My Deck", "--title", "My deck"]) == 0
    assert (project / "decks/my-deck.json").is_file()
    assert run(["new", "my-deck"]) == 1  # exists, no --force
    assert run(["export-csv", "fixture-full", "-o", str(tmp_path / "f.csv")]) == 0
    assert run(["import-csv", str(tmp_path / "f.csv"), "--id", "from-csv", "--title", "From CSV"]) == 0
    assert run(["info", "from-csv", "--json"]) == 0
    assert '"questions": 3' in capsys.readouterr().out
    assert run(["check"]) == 0
    assert run(["build"]) == 0
    assert run(["info", "nope"]) == 1


def test_cli_schema_prints_json(capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert run(["schema"]) == 0
    assert json.loads(capsys.readouterr().out)["title"] == "SparkQuill deck"


def test_cli_version(capsys):
    with pytest.raises(SystemExit):
        run(["--version"])
    assert __version__ in capsys.readouterr().out


# --- terminal quiz ------------------------------------------------------------

def test_parse_choice():
    assert parse_choice("2", 4, False) == [1]
    assert parse_choice("b", 4, False) == [1]
    assert parse_choice("1 3", 4, True) == [0, 2]
    assert parse_choice("A,C", 4, True) == [0, 2]
    for bad, multi in (("", False), ("9", False), ("1 2", False), ("z", True)):
        with pytest.raises(Exception):
            parse_choice(bad, 4, multi)


def test_terminal_quiz_runs_to_the_end(deck):
    session = QuizSession.create(deck, shuffle_questions=False, shuffle_choices=False, seed=1)
    answers = iter(["", "9", "1", "1", "1 2"])  # Enter after the lesson, one bad input, then A, A(True), A+B
    out = io.StringIO()
    score = play(deck, session, console=Console(out, colour=False, width=80), read=lambda _: next(answers))
    text = out.getvalue()
    assert score == 100
    assert "EXHIBIT" in text and "not one of the choices" in text and "RUN COMPLETE" in text
    assert "BRIEFING" in text and "longest prefix" in text and "⏱ 30s" in text
    assert "\x1b[" not in text


def test_wrapped_choices_hang_under_their_text():
    out = io.StringIO()
    Console(out, colour=False, width=30).wrap("word " * 12, "  [1] ")
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("  [1] word") and all(ln.startswith("      word") for ln in lines[1:])


def test_terminal_quiz_can_quit(deck):
    session = QuizSession.create(deck, seed=1)
    out = io.StringIO()
    assert play(deck, session, console=Console(out, colour=True), read=lambda _: "q") == -1
    assert "\x1b[" in out.getvalue()


def test_terminal_exam_marks_nothing_until_the_end(deck):
    session = QuizSession.create(deck, shuffle_questions=False, shuffle_choices=False, seed=1, exam_minutes=5)
    answers = iter(["9", "2", "1", "q"])  # one bad input, a wrong answer, a right one, then hand it in
    out = io.StringIO()
    score = play(deck, session, console=Console(out, colour=False, width=80), read=lambda _: next(answers))
    during, after = out.getvalue().split("EXAM COMPLETE")
    assert score == 33 and session.results().unanswered == [deck.questions[2].id]
    assert "05:00 left" in during or "04:59 left" in during
    assert "ACCESS" not in during and "Answer:" not in during and "BRIEFING" not in during
    assert "1 question(s) not answered" in after and "REVIEW" in after and after.count("Answer:") == 1


def test_terminal_exam_ends_with_its_clock(deck):
    session = QuizSession.create(deck, shuffle_questions=False, shuffle_choices=False, seed=1, exam_minutes=5)
    now = [0.0]

    def read(_):
        now[0] += 200
        return "1"
    out = io.StringIO()
    play(deck, session, console=Console(out, colour=False, width=80), read=read, clock=lambda: now[0])
    assert "TIME OUT" in out.getvalue() and session.score == 1 and len(session.results().unanswered) == 2


def test_play_exam_option_picks_the_minutes(monkeypatch):
    made = []
    monkeypatch.setattr("sparkquill.tui.play", lambda deck, session: made.append(session.exam_minutes) or -1)
    for extra in ([], ["--exam"], ["--exam", "45"]):
        assert run(["play", "python", "--limit", "10", *extra]) == 0
    assert made == [None, 12, 45]
    assert run(["play", "python", "--exam", "0"]) == 1


def test_terminal_quiz_takes_typed_answers():
    from tests.test_matching import commands_deck
    deck = commands_deck()
    session = QuizSession.create(deck, shuffle_questions=False, seed=1)
    answers = iter(["   ", "sh ip ro", "print( 'hi' )", "console.writeline(\"hi\");", "11.0.0.1", "", "LS  -LA"])
    prompts = []

    def read(prompt):
        prompts.append(prompt)
        return next(answers)

    out = io.StringIO()
    score = play(deck, session, console=Console(out, colour=False, width=80), read=read)
    text = out.getvalue()
    assert score == 80
    assert "Type an answer first." in text and "Pattern: 10(" in text and ":q on typed" in text
    assert prompts[0] == "R1# " and prompts[2] == ">>> "


def test_typed_question_quits_with_colon_q():
    from tests.test_matching import commands_deck
    deck = commands_deck()
    for quit_with in (":q", EOFError):
        def read(_, q=quit_with):
            if q is EOFError:
                raise EOFError
            return q
        session = QuizSession.create(deck, seed=1)
        assert play(deck, session, console=Console(io.StringIO(), colour=False), read=read) == -1


def test_list_and_built_in_decks_work_outside_the_repo(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)  # no decks/ here: ids come from the built-in decks
    assert run(["list"]) == 0
    out = capsys.readouterr().out
    assert "oscp" in out and "ccna-routing" in out
    assert run(["info", "python", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["id"] == "python"
    assert run(["info", "no-such-deck"]) == 1


def test_style_attribute_inside_a_code_sample_is_allowed(project):
    def mutate(root):
        page = root / "web/about.html"
        sample = '<pre><code>html = \'<td style="padding:2px">\'</code></pre>'
        page.write_text(page.read_text(encoding="utf-8").replace("</main>", sample + "</main>"), encoding="utf-8")
    mutate(project)
    problems, _ = check_project(Project(project))
    assert problems == []


@pytest.mark.parametrize("columns, width", [(0, 88), (5, 20), (72, 72), (300, 100)])
def test_console_width_survives_any_terminal(monkeypatch, columns, width):
    # Python 3.10 returns the 0 that some terminals report; textwrap then refuses to wrap.
    monkeypatch.setattr("sparkquill.tui.shutil.get_terminal_size", lambda fallback: os.terminal_size((columns, 24)))
    assert Console(io.StringIO()).width == width


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no pipes that break this way")
def test_a_reader_that_stops_early_is_no_error():
    p = subprocess.Popen([sys.executable, "-m", "sparkquill", "math", "solve(1/x + 1/(x+1) = 5/6)"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    p.stdout.close()
    assert p.stderr.read() == b""
    p.stderr.close()
    assert p.wait() == 141
