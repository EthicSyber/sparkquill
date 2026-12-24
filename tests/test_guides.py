"""Study guides: reference pages that name a deck are linked from it."""
from __future__ import annotations

import json
import re
from pathlib import Path

from sparkquill.academy import deck_guides, load_academy
from sparkquill.build import build, Project
from sparkquill.catalog import build_catalog
from sparkquill.models import Deck

ROOT = Path(__file__).resolve().parent.parent
ACADEMY = ROOT / "academy"
SHELF = load_academy(ACADEMY).academy.shelf("networking-reference")


def test_every_ccna_deck_has_study_guides():
    guides = deck_guides(load_academy(ACADEMY).academy)
    decks = {p.stem for p in (ROOT / "decks").glob("ccna-*.json")}
    assert decks == set(guides)
    for pages in guides.values():
        assert all((ACADEMY / "networking-reference").glob(f"*-{Path(p['url']).stem}.md") for p in pages)


def test_guides_end_with_questions_and_hide_the_answers():
    for page in SHELF.pages:
        if page.group != "Start here":
            assert "## Check yourself" in page.body and page.body.count(":::answer") >= 2, page.slug


def test_addresses_in_guides_are_private_or_for_documentation():
    allowed = re.compile(r"(?:0|10|127|169\.254|172\.(?:1[6-9]|2\d|3[0-2])|192\.168|198\.51\.100|203\.0\.113|22[4-9]|2[3-5]\d)\.")
    for page in SHELF.pages:
        for address in re.findall(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", page.body):
            assert allowed.match(address) or address in {"1.1.1.1", "2.2.2.2"}, f"{page.slug}: {address}"


def test_catalog_lists_guides_only_where_there_are_some():
    deck = Deck.from_dict({"schema": "sparkquill.deck/1", "id": "a", "title": "A", "questions": [
        {"id": "q1", "type": "true-false", "prompt": "Yes?", "choices": [{"id": "A", "text": "True"}, {"id": "B", "text": "False"}], "answer": "A"}]})
    guide = {"title": "One", "url": "academy/x-reference/one.html"}
    assert "guides" not in build_catalog([deck])["decks"][0]
    assert build_catalog([deck], {"a": [guide]})["decks"][0]["guides"] == [guide]


def test_the_site_links_guides_that_exist(tmp_path):
    build(Project(ROOT), tmp_path / "site")
    catalog = json.loads((tmp_path / "site" / "decks" / "index.json").read_text(encoding="utf-8"))
    guides = [g for d in catalog["decks"] for g in d.get("guides", [])]
    assert guides and all((tmp_path / "site" / g["url"]).is_file() for g in guides)
