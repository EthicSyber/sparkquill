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


def test_changelog_has_this_version():
    assert f"## [{__version__}]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_every_error_code_is_documented():
    doc = (ROOT / "docs" / "ERRORS.md").read_text(encoding="utf-8")
    missing = [c.value for c in ErrorCode if f"`{c.value}`" not in doc]
    assert not missing


def test_licence():
    assert "Copyright (c) 2026 EthicSyber" in (ROOT / "LICENSE").read_text(encoding="utf-8")
