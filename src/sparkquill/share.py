"""A whole deck or lab in one link.

``shared.html#deck=1.<token>`` or ``#lab=1.<token>``: the deck or lab as compact JSON, compressed (zlib, whose checksum catches a
link that was cut off or changed), in URL-safe base64. Browsers never send the part after ``#`` to a
server, so sharing needs no account and no server. ``1`` is the version of this packing. Links are out
in the world, so it stays readable forever; a new packing gets a new number.

``web/assets/js/core/share.js`` is the mirror of this module, and ``tests/fixtures/share.json`` keeps
the two in step. A link comes from a stranger: it is unpacked with a size limit and validated like any file.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import zlib
from typing import Any
from urllib.parse import unquote

from .errors import InvalidArgumentError, LegacyFormatError, ShareError
from .files import MAX_FILE_BYTES, ensure_deck_format
from .labs import LAB_SCHEMA, validate_lab
from .models import Deck

DEFAULT_SITE = "https://ethicsyber.github.io/sparkquill/"
PAGE = "shared.html"
VERSION = "1"
#: The most characters a link may have. Browsers take more; other programs that pass links on often don't.
MAX_LINK = 32_000

_DAMAGED_HINT = "It may have been cut off on the way. Ask for the link again, or for the file."


def _pack(data: dict[str, Any]) -> str:
    """``1.`` and the packed JSON."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    packed = zlib.compress(text.encode("utf-8", "replace"), 9)
    return f"{VERSION}.{base64.urlsafe_b64encode(packed).decode('ascii').rstrip('=')}"


def _unpack(token: str) -> Any:
    """The JSON in a token, not checked yet."""
    if len(token) > MAX_LINK:
        raise ShareError("This link is too long to be a share link.", hint=_DAMAGED_HINT)
    version, _, body = token.partition(".")
    if re.fullmatch(r"[0-9]+", version) and version != VERSION and body:
        raise ShareError("This link was made by a newer version of SparkQuill.", hint="Update SparkQuill, then open it again.")
    if version != VERSION or not re.fullmatch(r"[A-Za-z0-9_-]+", body):
        raise ShareError("This link holds no deck or lab, or it is damaged.", hint=_DAMAGED_HINT)
    try:
        stream = zlib.decompressobj()
        data = stream.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)), MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ShareError("What this link holds is too large.", hint=f"The limit is {MAX_FILE_BYTES // 1024 // 1024} MB.")
        if not stream.eof or stream.unused_data:
            raise ShareError("This link is damaged.", hint=_DAMAGED_HINT)
        return json.loads(data.decode("utf-8"))
    except (binascii.Error, zlib.error, ValueError, RecursionError) as err:
        raise ShareError("This link is damaged.", hint=_DAMAGED_HINT) from err


def pack_deck(deck: Deck) -> str:
    """The token of a deck: what comes after ``#deck=``."""
    return _pack(deck.to_dict())


def unpack_deck(token: str) -> Deck:
    """The deck in a token, checked like a deck file."""
    raw = _unpack(token)
    ensure_deck_format(raw, "The shared deck")
    return Deck.from_dict(raw, source="The shared deck")


def pack_lab(lab: dict[str, Any]) -> str:
    """The token of a lab: what comes after ``#lab=``."""
    return _pack(validate_lab(lab))


def unpack_lab(token: str) -> dict[str, Any]:
    """The lab in a token, checked like a lab file."""
    raw = _unpack(token)
    if not isinstance(raw, dict) or raw.get("schema") != LAB_SCHEMA:
        raise LegacyFormatError("The shared lab is not a SparkQuill lab.", hint=f'Labs must have "schema": "{LAB_SCHEMA}".')
    return validate_lab(raw, source="The shared lab")


def share_link(item: Deck | dict[str, Any], site: str = DEFAULT_SITE) -> str:
    """A link that opens a deck, or a lab (a dict), on ``site``, the address of a SparkQuill site."""
    if not re.fullmatch(r"https?://[^\s#?]+", site):
        raise InvalidArgumentError(f"{site!r} is not the address of a site.", hint="Write it like https://name.github.io/my-site/")
    title, part = (item.title, f"deck={pack_deck(item)}") if isinstance(item, Deck) else (item.get("title"), f"lab={pack_lab(item)}")
    link = f"{site.rstrip('/')}/{PAGE}#{part}"
    if len(link) > MAX_LINK:
        raise ShareError(f'"{title}" is too big for a link ({len(link):,} characters, the limit is {MAX_LINK:,}).',
                         hint="Put the file in a public GitHub repository or Gist and share its address from the website.")
    return link


def read_link(link: str) -> Deck | dict[str, Any]:
    """What a link holds: a :class:`Deck`, or a lab as a dict. Spaces and line breaks that a mail program put in are ignored."""
    text = re.sub(r"\s+", "", link)
    found = re.search(r"#(deck|lab)(?:=|%3D)(.*)", text, re.I)
    if found:
        token = re.sub(r"[^A-Za-z0-9_-]+$", "", found.group(2))
        return unpack_deck(token) if found.group(1).lower() == "deck" else unpack_lab(token)
    address = re.search(r"#from=(.*)", text)
    if address:
        raise ShareError("This link points to a file on GitHub instead of holding a deck or lab.",
                         hint=f"Download the file and use it as it is: {unquote(address.group(1))[:300]}")
    raise ShareError("This is not a link to a shared deck or lab.", hint=f"A share link has {PAGE}#deck= or {PAGE}#lab= in it.")


__all__ = ["DEFAULT_SITE", "MAX_LINK", "pack_deck", "pack_lab", "read_link", "share_link", "unpack_deck", "unpack_lab"]
