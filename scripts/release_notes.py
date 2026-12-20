"""Release helpers for .github/workflows/release.yml.

    python scripts/release_notes.py v1.2.1               # print that version's CHANGELOG section
    python scripts/release_notes.py --check-tag v1.2.1   # fail unless the tag matches the package version
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def package_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version = "([^"]+)"', text, re.M)
    if not m:
        raise SystemExit("No version in pyproject.toml.")
    return m.group(1)


def section(version: str) -> str:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|^\[[^\]]+\]: )", text, re.M | re.S)
    if not m or not m.group(1).strip():
        raise SystemExit(f"CHANGELOG.md has no notes for {version}.")
    return m.group(1).strip() + "\n"


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--check-tag":
        tag, version = argv[1], package_version()
        if tag != f"v{version}":
            print(f"Tag {tag} does not match the package version {version}. Tag v{version} instead.", file=sys.stderr)
            return 1
        section(version)  # the release also needs changelog notes
        print(f"Tag {tag} matches version {version}.")
        return 0
    if len(argv) == 1:
        sys.stdout.write(section(argv[0].removeprefix("v")))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
