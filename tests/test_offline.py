"""offline.json, the app manifest and the rules of the service worker. tests/browser/offline.spec.mjs tries it all in a browser."""
from __future__ import annotations

import json
import re

import pytest

from sparkquill import __version__
from sparkquill.build import Project, build
from sparkquill.offline import LEFT_OUT, content_hash, is_core

from .conftest import ROOT

WORKER = (ROOT / "web/sw.js").read_text(encoding="utf-8")
PAGE = b'<script src="../../assets/js/ui/guard.js?v=%s"></script><p>%s</p><span data-version>v%s</span>'


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return build(Project(ROOT), tmp_path_factory.mktemp("offline") / "_site").out


def test_a_page_counts_as_changed_only_when_its_content_is():
    old = content_hash("a.html", PAGE % (b"0123456789ab", b"text", b"1.0.0"))
    assert content_hash("a.html", PAGE % (b"ba9876543210", b"text", b"1.0.1")) == old
    assert content_hash("a.html", PAGE % (b"0123456789ab", b"other", b"1.0.0")) != old
    script = b'import "./assets/js/b.js?v=%s";'  # scripts of two versions must never mix, so their stamp counts
    assert content_hash("a.js", script % b"0123456789ab") != content_hash("a.js", script % b"ba9876543210")


def test_the_list_names_every_file_a_visitor_can_need(site):
    listed = json.loads((site / "offline.json").read_text(encoding="utf-8"))
    files = {f.relative_to(site).as_posix() for f in site.rglob("*") if f.is_file() and not f.name.startswith(".")}
    assert set(listed["files"]) == files - LEFT_OUT
    assert listed["version"] == __version__
    assert f"?v={listed['stamp']}" in (site / "index.html").read_text(encoding="utf-8")
    assert all(size == (site / path).stat().st_size for path, (_, size) in listed["files"].items())
    core = sum(size for path, (_, size) in listed["files"].items() if is_core(path))
    assert listed["sizes"]["core"]["bytes"] == core < listed["sizes"]["all"]["bytes"]
    assert listed["sizes"]["core"]["download"] < 5_000_000  # an installed app downloads this without asking


def test_the_app_manifest_names_pages_and_icons_that_exist(site):
    manifest = json.loads((site / "app.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        data = (site / icon["src"]).read_bytes()
        width, height = (int.from_bytes(data[i:i + 4], "big") for i in (16, 20))
        assert icon["sizes"] == f"{width}x{height}"
    assert {icon["sizes"] for icon in manifest["icons"]} >= {"192x192", "512x512"}
    assert all((site / shortcut["url"]).is_file() for shortcut in manifest["shortcuts"])


def test_every_page_can_be_installed(site):
    pages = [p for p in site.rglob("*.html") if p.name not in ("404.html", "runner.html")]
    assert [p for p in pages if not re.search(r'<link rel="manifest" href="(\.\./\.\./)?app\.webmanifest">', p.read_text(encoding="utf-8"))] == []


def test_the_runner_address_exists_only_in_the_service_worker(site):
    """Were it a real file, lesson examples could run without the sandbox (see runner() in sw.js)."""
    assert not list(site.glob("offline-runner*"))
    assert "const SANDBOX = 'sandbox allow-scripts allow-modals allow-forms';" in WORKER
