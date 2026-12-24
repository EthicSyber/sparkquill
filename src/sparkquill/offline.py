"""The list of files a browser needs to use the website offline (``offline.json``).

``web/sw.js`` reads it, downloads what it doesn't have yet and checks every file against its
hash. :func:`content_hash` and ``contentHash`` in ``sw.js`` must agree: a page that only got a new
script stamp or version number counts as unchanged, so an update doesn't fetch the whole Academy again.
"""
from __future__ import annotations

import gzip
import hashlib
import re
from pathlib import Path
from typing import Any

FORMAT = "sparkquill.offline/1"
#: Never part of the copy: the service worker itself, lists about the build, and the page GitHub serves for missing addresses.
LEFT_OUT = {"sw.js", "offline.json", "build-info.json", "404.html"}
#: Already compressed, so a server sends them as they are.
_COMPRESSED = {".png", ".gz", ".xlsx", ".parquet", ".woff2"}

_STAMP = re.compile(rb'(assets/(?:js|css)/[^"?#\s]+)\?v=[0-9a-f]{12}"')
_VERSION = re.compile(rb"<span data-version>v[^<]*</span>")


def content_hash(path: str, data: bytes) -> str:
    """16 hex digits of the SHA-256 of a file; for a page, without its script stamps and version number."""
    if path.endswith(".html"):
        data = _VERSION.sub(b"<span data-version></span>", _STAMP.sub(rb'\1"', data))
    return hashlib.sha256(data).hexdigest()[:16]


def is_core(path: str) -> bool:
    """Whether a file belongs to the small choice: everything but the Academy's pages and search index (``isIn`` in ``sw.js``)."""
    return not path.startswith("academy/") or path == "academy/index.json"


def offline_list(site: Path, version: str, stamp: str) -> dict[str, Any]:
    """The content of ``offline.json`` for the finished site in ``site``.

    ``files`` is ``{path: [hash, bytes]}``. ``sizes`` holds, for each choice, the bytes on the device
    and about how much is downloaded (GitHub Pages compresses text).
    """
    files: dict[str, list[Any]] = {}
    sizes = {"core": {"bytes": 0, "download": 0}, "all": {"bytes": 0, "download": 0}}
    for file in sorted(site.rglob("*")):
        path = file.relative_to(site).as_posix()
        if not file.is_file() or file.name.startswith(".") or path in LEFT_OUT:
            continue
        data = file.read_bytes()
        files[path] = [content_hash(path, data), len(data)]
        download = len(data) if file.suffix in _COMPRESSED else len(gzip.compress(data, 5))
        for choice in ("core", "all") if is_core(path) else ("all",):
            sizes[choice]["bytes"] += len(data)
            sizes[choice]["download"] += download
    return {"format": FORMAT, "version": version, "stamp": stamp, "sizes": sizes, "files": files}


__all__ = ["FORMAT", "LEFT_OUT", "content_hash", "is_core", "offline_list"]
