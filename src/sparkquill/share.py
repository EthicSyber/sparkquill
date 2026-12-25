"""A whole deck in one link.

``shared.html#deck=1.<token>``: the deck as compact JSON, compressed (zlib, whose checksum catches a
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
from urllib.parse import unquote

from .errors import InvalidArgumentError, ShareError
from .files import MAX_FILE_BYTES, ensure_deck_format
from .models import Deck

DEFAULT_SITE = "https://ethicsyber.github.io/sparkquill/"
PAGE = "shared.html"
VERSION = "1"
#: The most characters a link may have. Browsers take more; other programs that pass links on often don't.
MAX_LINK = 32_000
NAME = "The shared deck"

_DAMAGED_HINT = "It may have been cut off on the way. Ask for the link again, or for the deck file."


def pack_deck(deck: Deck) -> str:
    """The token of a deck: ``1.`` and the packed JSON."""
    text = json.dumps(deck.to_dict(), ensure_ascii=False, separators=(",", ":"))
    packed = zlib.compress(text.encode("utf-8", "replace"), 9)
    return f"{VERSION}.{base64.urlsafe_b64encode(packed).decode('ascii').rstrip('=')}"


def unpack_deck(token: str) -> Deck:
    """The deck in a token, checked like a deck file."""
    if len(token) > MAX_LINK:
        raise ShareError("This link is too long to be a shared deck.", hint=_DAMAGED_HINT)
    version, _, body = token.partition(".")
    if re.fullmatch(r"[0-9]+", version) and version != VERSION and body:
        raise ShareError("This link was made by a newer version of SparkQuill.", hint="Update SparkQuill, then open it again.")
    if version != VERSION or not re.fullmatch(r"[A-Za-z0-9_-]+", body):
        raise ShareError("This link holds no deck, or it is damaged.", hint=_DAMAGED_HINT)
    try:
        stream = zlib.decompressobj()
        data = stream.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)), MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ShareError("The deck in this link is too large.", hint=f"The limit is {MAX_FILE_BYTES // 1024 // 1024} MB.")
        if not stream.eof or stream.unused_data:
            raise ShareError("This link is damaged.", hint=_DAMAGED_HINT)
        raw = json.loads(data.decode("utf-8"))
    except (binascii.Error, zlib.error, ValueError, RecursionError) as err:
        raise ShareError("This link is damaged.", hint=_DAMAGED_HINT) from err
    ensure_deck_format(raw, NAME)
    return Deck.from_dict(raw, source=NAME)


def share_link(deck: Deck, site: str = DEFAULT_SITE) -> str:
    """A link that opens ``deck`` on ``site``, the address of a SparkQuill site."""
    if not re.fullmatch(r"https?://[^\s#?]+", site):
        raise InvalidArgumentError(f"{site!r} is not the address of a site.", hint="Write it like https://name.github.io/my-site/")
    link = f"{site.rstrip('/')}/{PAGE}#deck={pack_deck(deck)}"
    if len(link) > MAX_LINK:
        raise ShareError(f'"{deck.title}" is too big for a link ({len(link):,} characters, the limit is {MAX_LINK:,}).',
                         hint="Put the deck file in a public GitHub repository or Gist and share its address from the website.")
    return link


def read_link(link: str) -> Deck:
    """The deck in a link. Spaces and line breaks that a mail program put in are ignored."""
    text = re.sub(r"\s+", "", link)
    found = re.search(r"#deck(?:=|%3D)(.*)", text, re.I)
    if found:
        return unpack_deck(re.sub(r"[^A-Za-z0-9_-]+$", "", found.group(1)))
    address = re.search(r"#from=(.*)", text)
    if address:
        raise ShareError("This link points to a file on GitHub instead of holding the deck.",
                         hint=f"Download the file and use it as it is: {unquote(address.group(1))[:300]}")
    raise ShareError("This is not a link to a shared deck.", hint=f"A share link has {PAGE}#deck= in it.")


__all__ = ["DEFAULT_SITE", "MAX_LINK", "pack_deck", "read_link", "share_link", "unpack_deck"]
