"""Docs and metadata that must stay in step with the code."""
import json
import re

from sparkquill import __version__
from sparkquill.errors import ErrorCode
from tests.conftest import ROOT


def test_versions_agree():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'^version = "([^"]+)"', pyproject, re.M).group(1) == __version__
    assert json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"] == __version__
    lock = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))
    assert lock["version"] == lock["packages"][""]["version"] == __version__


def test_changelog_has_this_version():
    assert f"## [{__version__}]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_every_error_code_is_documented():
    doc = (ROOT / "docs" / "ERRORS.md").read_text(encoding="utf-8")
    missing = [c.value for c in ErrorCode if f"`{c.value}`" not in doc]
    assert not missing


def test_licence():
    assert "Copyright (c) 2026 EthicSyber" in (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_readme_links_work_on_pypi():
    """PyPI shows README.md without the repository, so links and images must be absolute."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    relative = re.findall(r'(?:src|href)="(?!https://|#)[^"]+"|\]\((?!https://|#)[^)]+\)', readme)
    assert relative == []


def test_release_notes_and_tag_check(capsys):
    import subprocess
    import sys
    script = ROOT / "scripts" / "release_notes.py"
    ok = subprocess.run([sys.executable, str(script), "--check-tag", f"v{__version__}"], capture_output=True, text=True)
    assert ok.returncode == 0
    bad = subprocess.run([sys.executable, str(script), "--check-tag", "v0.0.1"], capture_output=True, text=True)
    assert bad.returncode == 1 and "does not match" in bad.stderr
    notes = subprocess.run([sys.executable, str(script), f"v{__version__}"], capture_output=True, text=True)
    assert notes.returncode == 0 and notes.stdout.strip()
    assert "## [" not in notes.stdout


def test_release_workflow_uses_trusted_publishing():
    wf = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "id-token: write" in wf and "pypa/gh-action-pypi-publish" in wf
    assert "password" not in wf and "PYPI_API_TOKEN" not in wf


def test_only_a_fully_tested_site_is_published():
    """The deploy waits for every other CI job, and no other workflow publishes the site."""
    folder = ROOT / ".github" / "workflows"
    assert [p.name for p in folder.glob("*.yml") if "deploy-pages" in p.read_text(encoding="utf-8")] == ["ci.yml"]
    jobs = (folder / "ci.yml").read_text(encoding="utf-8").split("\njobs:\n")[1]
    names = re.findall(r"^  ([a-z]+):$", jobs, re.M)
    needs = re.search(r"^  deploy:\n.*?needs: \[(.*?)\]", jobs, re.M | re.S).group(1).split(", ")
    assert "site" in names and sorted(needs) == sorted(set(names) - {"deploy"})


def test_ci_runs_every_part_of_the_browser_tests():
    """A part that's missing from the matrix would be skipped without a word, and each part opens the build that gets published."""
    jobs = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    parts = [int(n) for n in re.search(r"part: \[(.*?)\]", jobs).group(1).split(", ")]
    shards = re.findall(r"--shard=\$\{\{ matrix\.part \}\}/(\d+)", jobs)
    assert shards == [str(len(parts))] and parts == list(range(1, len(parts) + 1))
    assert jobs.count("sparkquill build --out _site") == 1 and jobs.count("name: github-pages") == 3   # two downloads and the deploy's environment


def test_ci_jobs_install_what_their_tests_call():
    """The browser tests call `sparkquill`, and a job without it only fails on GitHub."""
    jobs = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8").split("\njobs:\n")[1]
    job = {name: text for name, text in re.findall(r"^  ([a-z]+):\n((?:(?:    .*)?\n)+)", jobs + "\n", re.M)}
    calls = [p.name for p in sorted((ROOT / "tests" / "browser").glob("*.mjs")) if re.search(r"""(?:execFileSync|spawnSync|spawn)\('sparkquill'""", p.read_text(encoding="utf-8"))]
    assert calls == ["starter.spec.mjs"] and "npm run test:browser" in job["browser"]
    for name, text in job.items():
        if "npm run test:browser" in text or re.search(r"run: sparkquill ", text):
            assert re.search(r"actions/setup-python@.*pip install -e ", text, re.S), name
        if re.search(r"run: npm (?:run|test)", text):
            assert re.search(r"actions/setup-node@.*npm ci", text, re.S), name


def test_package_ships_the_decks():
    """`python -m build` makes the wheel from the sdist, so both must carry decks/."""
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"decks" = "sparkquill/data/decks"' in pyproject
    sdist = re.search(r"\[tool\.hatch\.build\.targets\.sdist\]\ninclude = \[(.*?)\]", pyproject).group(1)
    assert '"decks"' in sdist


def test_python_reference_examples_run(monkeypatch, capsys):
    """Every ```python block in docs/PYTHON.md runs as written from the repository root."""
    monkeypatch.chdir(ROOT)
    text = (ROOT / "docs" / "PYTHON.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", text, re.S)
    assert len(blocks) >= 15
    for i, block in enumerate(blocks):
        exec(compile(block, f"docs/PYTHON.md block {i + 1}", "exec"), {})


def test_python_reference_covers_the_api():
    """Every public name and every CLI command appears in docs/PYTHON.md."""
    import sparkquill
    from sparkquill.cli import make_parser
    doc = (ROOT / "docs" / "PYTHON.md").read_text(encoding="utf-8")
    missing = [n for n in sparkquill.__all__ if n != "__version__" and n not in doc]
    commands = make_parser()._subparsers._group_actions[0].choices
    headings = "\n".join(line for line in doc.splitlines() if line.startswith("### "))
    missing += [f"`{c}`" for c in commands if f"`{c}`" not in headings]
    assert not missing
