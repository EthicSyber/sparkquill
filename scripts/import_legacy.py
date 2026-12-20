"""Re-create decks/ from the original CCNA_STUDY and QuizModel projects.

    python scripts/import_legacy.py <folder-with-CCNA_STUDY-and-Quiz> [--out decks] [--check]

Uses scripts/legacy_manifest.json for ids, titles and tags. ``--check`` only
compares the result with what is in decks/ (exit 1 on any difference).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sparkquill.errors import SparkQuillError
from sparkquill.files import dumps_deck, read_json, save_deck
from sparkquill.legacy import convert

HERE = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("legacy_root")
    ap.add_argument("--out", default="decks")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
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
        if args.check:
            same = target.exists() and target.read_text(encoding="utf-8") == dumps_deck(result.deck)
            print(f"{'✓' if same else '✗'} {target}")
            failed += not same
        else:
            save_deck(result.deck, target)
            print(f"✓ {target}  {len(result.deck)} questions  <- {entry['source']}")
            for fix in result.fixes:
                print(f"    fix: {fix}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
