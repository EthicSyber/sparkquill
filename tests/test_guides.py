"""Study guides: reference pages that name a deck are linked from it."""
from __future__ import annotations

import json
import re
from pathlib import Path

from sparkquill.academy import deck_guides, lab_guides, load_academy
from sparkquill.build import build, Project
from sparkquill.catalog import build_catalog
from sparkquill.labs import build_lab_catalog
from sparkquill.models import Deck

ROOT = Path(__file__).resolve().parent.parent
ACADEMY = ROOT / "academy"
SHELF = load_academy(ACADEMY).academy.shelf("networking-reference")


def tagged(folder: str) -> set[str]:
    return {p.stem for p in (ROOT / folder).glob("*.json") if "ccna" in json.loads(p.read_text(encoding="utf-8")).get("tags", [])}


def test_every_ccna_deck_has_study_guides():
    guides = deck_guides(load_academy(ACADEMY).academy)
    assert tagged("decks") == set(guides)
    for pages in guides.values():
        assert all((ACADEMY / "networking-reference").glob(f"*-{Path(p['url']).stem}.md") for p in pages)


def test_guides_end_with_questions_and_hide_the_answers():
    for page in SHELF.pages:
        if page.group != "Start here":
            assert "## Check yourself" in page.body and page.body.count(":::answer") >= 2, page.slug


def test_addresses_in_guides_are_private_or_for_documentation():
    allowed = re.compile(r"(?:0|10|127|169\.254|172\.(?:1[6-9]|2\d|3[0-2])|192\.168|192\.0\.2|198\.51\.100|203\.0\.113|22[4-9]|2[3-5]\d)\.")
    for page in SHELF.pages:
        for address in re.findall(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", page.body):
            assert allowed.match(address) or address in {"1.1.1.1", "2.2.2.2"}, f"{page.slug}: {address}"


def test_every_topic_guide_is_under_an_exam_topic():
    exam = json.loads((ROOT / "exams" / "ccna.json").read_text(encoding="utf-8"))
    listed = {g for d in exam["domains"] for t in d["topics"] for g in t.get("guides", [])}
    assert {f"networking-reference/{p.slug}" for p in SHELF.pages if p.group != "Start here"} <= listed


def test_labs_know_their_guides():
    guides = lab_guides(load_academy(ACADEMY).academy)
    assert [g["title"] for g in guides["cisco-nat-pat"]] == ["NAT and PAT"]
    lab = {"id": "a", "title": "A", "platform": "linux", "shell": "bash", "objectives": []}
    page = {"title": "One", "url": "academy/x-reference/one.html"}
    assert "guides" not in build_lab_catalog([lab])["labs"][0]
    assert build_lab_catalog([lab], {"a": [page]})["labs"][0]["guides"] == [page]


def test_catalog_lists_guides_only_where_there_are_some():
    deck = Deck.from_dict({"schema": "sparkquill.deck/1", "id": "a", "title": "A", "questions": [
        {"id": "q1", "type": "true-false", "prompt": "Yes?", "choices": [{"id": "A", "text": "True"}, {"id": "B", "text": "False"}], "answer": "A"}]})
    guide = {"title": "One", "url": "academy/x-reference/one.html"}
    assert "guides" not in build_catalog([deck])["decks"][0]
    assert build_catalog([deck], {"a": [guide]})["decks"][0]["guides"] == [guide]


def test_the_site_links_guides_that_exist(tmp_path):
    build(Project(ROOT), tmp_path / "site")
    catalog = json.loads((tmp_path / "site" / "decks" / "index.json").read_text(encoding="utf-8"))
    labs = json.loads((tmp_path / "site" / "labs" / "index.json").read_text(encoding="utf-8"))
    guides = [g for entry in catalog["decks"] + labs["labs"] for g in entry.get("guides", [])]
    assert guides and all((tmp_path / "site" / g["url"]).is_file() for g in guides)
