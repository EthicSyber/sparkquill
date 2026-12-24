"""The deck catalog (``index.json``) the web app reads. Always generated, never hand-edited."""
from __future__ import annotations

from typing import Any, Iterable

from .models import Deck
from .schema import CATALOG_SCHEMA

#: Decks listed here come first, in this order; others follow by title.
PREFERRED_ORDER = (
    "ccna-subnetting", "ccna-switching", "ccna-routing", "ccna-security", "ccna-labs",
    "ccna-mixed-expert", "security-plus", "cysa-plus", "pentest-plus", "secai-plus", "ejpt", "ceh", "oscp", "cpent",
    "python", "csharp", "web-dev", "shells-use-cases", "sysrecon-linux", "sysrecon-macos", "sysrecon-windows",
    "osi-model", "http-status-codes", "computing-trivia",
)


def build_catalog(decks: Iterable[Deck]) -> dict[str, Any]:
    def rank(d: Deck) -> tuple[int, str]:
        i = PREFERRED_ORDER.index(d.id) if d.id in PREFERRED_ORDER else len(PREFERRED_ORDER)
        return i, d.title.lower()

    entries = [{
        "id": d.id,
        "file": f"{d.id}.json",
        "title": d.title,
        "description": d.description,
        "tags": list(d.tags),
        "count": len(d.questions),
    } for d in sorted(decks, key=rank)]
    return {"schema": CATALOG_SCHEMA, "decks": entries}
