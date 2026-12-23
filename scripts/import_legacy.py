"""Convert the original CCNA_STUDY and QuizModel projects to decks.

    python scripts/import_legacy.py <folder-with-CCNA_STUDY-and-Quiz> --out <folder>

Uses scripts/legacy_manifest.json for ids, titles and tags. The
decks in decks/ have been corrected since (v1.22.4), so they no longer match the
originals: write the result to another folder and compare by hand.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sparkquill.errors import SparkQuillError
from sparkquill.files import read_json, save_deck
from sparkquill.legacy import convert

HERE = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("legacy_root")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if Path(args.out).resolve() == HERE.parent / "decks":
        ap.error("decks/ holds the corrected questions; choose another folder")
    manifest = json.loads((HERE / "legacy_manifest.json").read_text(encoding="utf-8"))
    failed = 0
    for entry in manifest["decks"]:
        src = Path(args.legacy_root) / entry["source"]
        try:
            result = convert(read_json(src, lenient=True), title=entry["title"], deck_id=entry["id"],
                             description=entry.get("description", ""), tags=entry.get("tags", ()))
        except SparkQuillError as err:
            print(f"✗ {entry['id']}: {err}", file=sys.stderr)
            failed += 1
            continue
        target = Path(args.out) / f"{result.deck.id}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        save_deck(result.deck, target)
        print(f"✓ {target}  {len(result.deck)} questions  <- {entry['source']}")
        for fix in result.fixes:
            print(f"    fix: {fix}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
