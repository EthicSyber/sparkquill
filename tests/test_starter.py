"""New sites (``sparkquill init``) and the second package, sparkquill-core."""
import json
import re

import pytest

from sparkquill import starter
from sparkquill.build import Project, build, check_project, site_setting
from sparkquill.cli import run
from sparkquill.errors import BuildError, InvalidArgumentError
from sparkquill.starter import CONTENT, WEB_CONTENT, create_site
from tests.conftest import ROOT


@pytest.fixture(scope="module")
def bare(tmp_path_factory):
    folder = tmp_path_factory.mktemp("sites") / "ember-notes"
    return create_site(folder, data=False)


def pages(site):
    return {p.name: p.read_text(encoding="utf-8") for p in (site.folder / "web").glob("*.html")}


def test_a_site_without_content_builds(bare):
    assert (bare.name, bare.data) == ("Ember Notes", False)
    assert check_project(Project(bare.folder))[0] == []
    out = build(Project(bare.folder)).out
    info = json.loads((out / "build-info.json").read_text(encoding="utf-8"))
    assert (info["decks"], info["labs"], info["lessons"]) == (1, 1, 2)
    lesson = (out / "academy/first-track/write-a-lesson.html").read_text(encoding="utf-8")
    assert "Ember Notes Academy</title>" in lesson and "Practice in Ember Notes" in lesson


def test_a_site_without_content_has_only_the_examples(bare):
    """Every content file is one of the starter's own."""
    for part in (*CONTENT, *(f"web/{p}" for p in WEB_CONTENT)):
        top = bare.folder / part
        files = [p for p in top.rglob("*") if p.is_file()] if top.is_dir() else [top] if top.is_file() else []
        for file in files:
            assert file.read_bytes() == (ROOT / "starter" / file.relative_to(bare.folder)).read_bytes()


def test_a_site_has_its_own_name_links_and_storage(bare):
    for name, text in pages(bare).items():
        links = set(re.findall(r'href="(https://[^"]*(?:ethicsyber|pypi)[^"]*)"', text, re.I))
        credit = {"https://github.com/EthicSyber", "https://github.com/EthicSyber/sparkquill"}
        docs = {"https://github.com/EthicSyber/sparkquill/blob/main/docs/PYTHON.md"} if name == "api.html" else set()
        assert links <= credit | docs, name
        if name not in ("404.html", "runner.html"):
            assert "MIT &copy; 2026" in text and links >= credit, name
            assert "EMBER NOTES" in text and "SPARKQUILL" not in text, name
        assert re.search(r"<title>(.*?)</title>", text).group(1).startswith("Ember Notes"), name
    project = Project(bare.folder)
    assert site_setting(project, "core/site.js", "SITE_NAME") == "Ember Notes"
    assert site_setting(project, "core/site.js", "REPOSITORY") == ""
    assert site_setting(project, "core/site.js", "NAMESPACE") == "ember-notes:v1:"
    assert "'ember-notes:v1:settings'" in (project.web / "assets/js/ui/guard.js").read_text(encoding="utf-8")
    assert "Copyright (c) 2026 EthicSyber" in (bare.folder / "LICENSE-SPARKQUILL").read_text(encoding="utf-8")


def test_a_site_keeps_building_after_the_package_moves_on(bare, monkeypatch, tmp_path):
    monkeypatch.setattr("sparkquill.build.__version__", "99.0.0")
    version = site_setting(Project(bare.folder), "ui/shell.js", "VERSION")
    out = build(Project(bare.folder), tmp_path / "out").out
    assert json.loads((out / "offline.json").read_text(encoding="utf-8"))["version"] == version != "99.0.0"


def test_a_site_with_content_gets_all_of_it(tmp_path):
    site = create_site(tmp_path / "copy", name="Tom & \"Söhne's\"", repository="tom/site.io")
    assert site.data
    for folder in CONTENT:
        def listing(root):
            return {p.relative_to(root).as_posix() for p in (root / folder).rglob("*") if p.is_file() and p.name != ".DS_Store"}
        assert listing(site.folder) == listing(ROOT)
    home = pages(site)["index.html"]
    assert "<title>Tom &amp; &quot;Söhne&#x27;s&quot; · Home</title>" in home
    assert 'href="https://github.com/tom/site.io"' in home and 'href="https://github.com/tom/site.io/issues"' in home
    assert site_setting(Project(site.folder), "core/site.js", "SITE_NAME") == site.name


def test_init_command(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run(["init", "my-site", "--no-data", "--name", "Kiln"]) == 0
    assert "Kiln is ready" in capsys.readouterr().out
    assert run(["init", "my-site"]) == 1
    assert "not an empty folder" in capsys.readouterr().err
    monkeypatch.chdir(tmp_path / "my-site")
    assert run(["achievements"]) == 0
    assert "first-steps" in capsys.readouterr().out
    workflow = (tmp_path / "my-site/.github/workflows/publish.yml").read_text(encoding="utf-8")
    assert re.search(r'pip install "sparkquill==\d', workflow) and "${{ steps.deployment" in workflow


def test_a_fresh_git_repository_can_become_a_site(tmp_path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    assert (create_site(tmp_path / "repo", data=False).folder / ".git").is_dir()


@pytest.mark.parametrize("options", [{"name": ""}, {"name": "x" * 41}, {"name": "two\nlines"}, {"repository": "https://github.com/a/b"}])
def test_bad_options_write_nothing(tmp_path, options):
    with pytest.raises(InvalidArgumentError):
        create_site(tmp_path / "site", data=False, **options)
    assert list(tmp_path.iterdir()) == []


def test_a_failure_leaves_nothing_behind(tmp_path, monkeypatch):
    monkeypatch.setattr(starter, "_ABOUT_CONTENT", (("index.html", "no such text", ""),))
    with pytest.raises(BuildError):
        create_site(tmp_path / "site", data=False)
    assert list(tmp_path.iterdir()) == []


def test_without_the_content_installed(tmp_path, monkeypatch, capsys):
    real = starter._part
    monkeypatch.setattr(starter, "_part", lambda name: None if name in CONTENT else real(name))
    with pytest.raises(InvalidArgumentError):
        create_site(tmp_path / "a", data=True)
    site = create_site(tmp_path / "b")
    assert (site.data, site.package) == (False, "sparkquill-core")
    assert "pip install sparkquill-core" in (site.folder / "README.md").read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        run(["--version"])
    assert "sparkquill-core" in capsys.readouterr().out


def test_the_core_package_matches_the_full_one():
    core = ROOT / "packaging" / "core"
    assert (core / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()
    texts = [p.read_text(encoding="utf-8") for p in (ROOT / "pyproject.toml", core / "pyproject.toml")]
    for key in ("requires-python", "dependencies", "sparkquill"):
        values = {re.search(rf"^{key} = (.*)$", text, re.M).group(1) for text in texts}
        assert len(values) == 1, key
    for name in ("release.yml", "ci.yml"):
        workflow = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        assert "scripts/check_packages.py dist dist-core" in workflow
