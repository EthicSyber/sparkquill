from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from sparkquill.docpages import SOURCES

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"


@pytest.fixture(autouse=True)
def _isolated_profile(tmp_path_factory, monkeypatch):
    """Never let a test write the real ~/.sparkquill/profile.json."""
    monkeypatch.setenv("SPARKQUILL_HOME", str(tmp_path_factory.mktemp("sq-home")))


def sample_dict(**overrides):
    deck = json.loads((FIXTURES / "valid" / "full.json").read_text(encoding="utf-8"))
    deck.update(overrides)
    return copy.deepcopy(deck)


@pytest.fixture
def full_dict():
    return sample_dict()


@pytest.fixture
def deck():
    from sparkquill import Deck
    return Deck.from_dict(sample_dict())


@pytest.fixture
def project(tmp_path):
    """A copy of the real web app plus two small decks, safe to break."""
    import shutil
    root = tmp_path / "proj"
    shutil.copytree(ROOT / "web", root / "web")
    docs_page = root / "web" / "docs.html"  # there is no Academy here for it to link to
    docs_page.write_text(re.sub(r'<section id="docs-academy".*?</section>', "", docs_page.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    (root / "docs").mkdir()
    for source in SOURCES:
        (shutil.copytree if (ROOT / "docs" / source).is_dir() else shutil.copy2)(ROOT / "docs" / source, root / "docs" / source)
    shutil.copytree(ROOT / "schema", root / "schema")
    shutil.copy2(ROOT / "package.json", root / "package.json")
    (root / "decks" / "images").mkdir(parents=True)
    (root / "decks" / "images" / "two-routes.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9"/></svg>', encoding="utf-8")
    for name in ("minimal", "full"):
        data = json.loads((FIXTURES / "valid" / f"{name}.json").read_text(encoding="utf-8"))
        (root / "decks" / f"{data['id']}.json").write_text(json.dumps(data), encoding="utf-8")
    return root
