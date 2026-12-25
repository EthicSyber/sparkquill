"""Decks and labs in a link (sparkquill.share). The web app reads the same links: tests/js/share.test.mjs."""
import base64
import json
import re
import zlib

import pytest

from sparkquill import Deck, load_deck
from sparkquill.build import SHARED_CSP
from sparkquill.cli import run
from sparkquill.errors import InvalidArgumentError, ShareError, SparkQuillError
from sparkquill.labs import load_lab
from sparkquill.share import MAX_LINK, pack_deck, pack_lab, read_link, share_link, unpack_deck, unpack_lab
from tests.conftest import FIXTURES, ROOT

CASES = json.loads((FIXTURES / "share.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", CASES["good"])
def test_good_links_open(name):
    assert read_link(CASES["good"][name]) == Deck.from_dict(CASES["deck"])


@pytest.mark.parametrize("name", CASES["goodLabs"])
def test_good_lab_links_open(name):
    assert read_link(CASES["goodLabs"][name]) == CASES["lab"]


@pytest.mark.parametrize("name", CASES["bad"])
def test_bad_links_say_what_is_wrong(name):
    case = CASES["bad"][name]
    with pytest.raises(SparkQuillError) as info:
        read_link(case["link"])
    assert info.value.code.value == case["code"] and info.value.hint


def test_every_kind_of_question_survives():
    for path in sorted((FIXTURES / "valid").glob("*.json")):
        deck = Deck.from_dict(json.loads(path.read_text(encoding="utf-8")))
        assert unpack_deck(pack_deck(deck)) == deck, path.name


def test_every_published_lab_fits_in_a_link():
    for path in sorted((ROOT / "labs").glob("*.json")):
        lab = load_lab(path)
        assert unpack_lab(pack_lab(lab)) == lab, path.name
        assert len(share_link(lab)) <= MAX_LINK


def test_a_small_link_cannot_unpack_to_something_huge():
    bomb = base64.urlsafe_b64encode(zlib.compress(b" " * (15 * 1024 * 1024), 9)).decode().rstrip("=")
    assert len(bomb) < MAX_LINK
    with pytest.raises(ShareError, match="too large"):
        unpack_deck("1." + bomb)


def test_links_that_are_not_a_deck():
    with pytest.raises(ShareError) as info:
        read_link("https://example.org/shared.html#from=https%3A%2F%2Fgist.github.com%2Fabc")
    assert "https://gist.github.com/abc" in info.value.hint
    with pytest.raises(ShareError):
        read_link("https://example.org/")


def test_the_site_and_the_limit(deck):
    assert share_link(deck, "https://example.org/quiz").startswith("https://example.org/quiz/shared.html#deck=1.")
    for site in ("example.org", "javascript:alert(1)", "https://example.org/#x"):
        with pytest.raises(InvalidArgumentError):
            share_link(deck, site)
    with pytest.raises(ShareError, match="too big for a link"):
        share_link(load_deck(ROOT / "decks" / "ccna-routing.json"))


def test_cli_share_and_import(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NO_COLOR", "1")
    assert run(["share", str(ROOT / "decks" / "osi-model.json"), "--site", "https://example.org/"]) == 0
    link = capsys.readouterr().out.strip()
    assert re.fullmatch(r"https://example\.org/shared\.html#deck=1\.[\w-]+", link)
    assert run(["import-link", link]) == 0
    assert (tmp_path / "decks/osi-model.json").read_text(encoding="utf-8") == (ROOT / "decks/osi-model.json").read_text(encoding="utf-8")
    assert run(["import-link", link]) == 1  # exists, no --force
    assert run(["import-link", link[:-5]]) == 1
    assert "SQ_SHARE_LINK" in capsys.readouterr().err


def test_cli_share_and_import_a_lab(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NO_COLOR", "1")
    lab = ROOT / "labs" / "bash-basics.json"
    assert run(["share", str(lab)]) == 0
    link = capsys.readouterr().out.strip()
    assert "/shared.html#lab=1." in link
    assert run(["import-link", link]) == 0
    assert "objectives" in capsys.readouterr().out
    assert (tmp_path / "labs/bash-basics.json").read_text(encoding="utf-8") == lab.read_text(encoding="utf-8")
    assert run(["import-link", link]) == 1  # exists, no --force
    capsys.readouterr()
    # By id: the file that was just saved here, then nothing at all.
    assert run(["share", "bash-basics"]) == 0
    assert capsys.readouterr().out.strip() == link
    assert run(["share", "no-such-thing"]) == 1
    assert "No deck or lab file or id" in capsys.readouterr().err


def test_only_the_shared_page_reaches_another_origin():
    pages = {p.name: re.search(r'Content-Security-Policy" content="([^"]+)', p.read_text(encoding="utf-8")).group(1) for p in (ROOT / "web").glob("*.html")}
    assert [name for name, csp in pages.items() if "https:" in csp] == ["shared.html"]
    assert pages["shared.html"] == SHARED_CSP
