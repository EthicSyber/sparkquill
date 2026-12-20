"""Turn the Markdown in ``docs/`` into safe HTML for the website.

Only the Markdown the docs use is supported: ATX headings, paragraphs, fenced
code blocks, pipe tables, ``-``/``*`` and numbered lists, block quotes, ``---``
rules, and inline code, bold, italics and links. Every piece of text is
HTML-escaped, raw HTML in the source is shown as text, and only ``https:``,
``http:``, ``mailto:`` and ``#anchor`` links are kept. Relative links such as
``SCHEMA.md#terminal-labs`` are pointed at the file on GitHub (``link_base``).

Heading ids follow GitHub's rule (``### `Deck`, `Question` `` becomes
``deck-question``), so anchors written for GitHub work on the site too.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

from .errors import InvalidArgumentError

__all__ = ["Heading", "Rendered", "render_markdown", "slugify"]

DOCS_BASE = "https://github.com/EthicSyber/sparkquill/blob/main/docs/"

_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
_FENCE = re.compile(r"^(```+|~~~+)[ \t]*([A-Za-z0-9_+-]*)[ \t]*$")
_BULLET = re.compile(r"^([ \t]*)[-*+][ \t]+(.*)$")
_NUMBER = re.compile(r"^([ \t]*)[0-9]{1,9}[.)][ \t]+(.*)$")
_RULE = re.compile(r"^[ \t]*(?:-[ \t]*){3,}$|^[ \t]*(?:\*[ \t]*){3,}$")
_TABLE_SEP = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$")
_INLINE = re.compile(r"(`+)(.+?)\1|\*\*(.+?)\*\*|(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])|\[([^\]]+)\]\(([^)\s]+)\)")
_SAFE_SCHEME = re.compile(r"^(?:https?:|mailto:)", re.IGNORECASE)
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_SLUG_DROP = re.compile(r"[^\w\- ]", re.UNICODE)


@dataclass(frozen=True)
class Heading:
    """One heading: its level (1 to 6), anchor id and plain text."""

    level: int
    id: str
    text: str


@dataclass
class Rendered:
    """The HTML for a document and its headings, in order."""

    html: str
    headings: list[Heading] = field(default_factory=list)
    title: str = ""


def slugify(text: str) -> str:
    """GitHub's heading anchor: lower case, punctuation dropped, spaces to hyphens."""
    plain = re.sub(r"`|\*\*|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", text)
    return _SLUG_DROP.sub("", plain.strip().lower()).replace(" ", "-")


def _plain(text: str) -> str:
    """Heading text without Markdown marks, for the contents list."""
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("`", "").replace("**", "")


def _href(target: str, link_base: str) -> str | None:
    if target.startswith("#"):
        return target
    if _SAFE_SCHEME.match(target):
        return target
    if _SCHEME.match(target) or target.startswith(("/", "\\")) or ".." in target:
        return None
    return link_base + target


def _inline(text: str, link_base: str) -> str:
    out: list[str] = []
    pos = 0
    for m in _INLINE.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        if m.group(1):
            out.append(f"<code>{html.escape(m.group(2).strip() or m.group(2), quote=False)}</code>")
        elif m.group(3) is not None:
            out.append(f"<strong>{_inline(m.group(3), link_base)}</strong>")
        elif m.group(4) is not None:
            out.append(f"<em>{_inline(m.group(4), link_base)}</em>")
        else:
            href = _href(m.group(6), link_base)
            label = _inline(m.group(5), link_base)
            if href is None:
                out.append(label)
            else:
                external = ' rel="noopener"' if href.startswith(("http:", "https:")) else ""
                out.append(f'<a href="{html.escape(href, quote=True)}"{external}>{label}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def _cells(row: str) -> list[str]:
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    cells, cur, in_code = [], [], False
    i = 0
    while i < len(row):
        ch = row[i]
        if ch == "\\" and i + 1 < len(row) and row[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def render_markdown(text: str, *, link_base: str = DOCS_BASE, skip_title: bool = True) -> Rendered:
    """Render ``text`` to HTML. With ``skip_title`` the first ``#`` heading becomes ``Rendered.title`` instead."""
    if not isinstance(text, str):
        raise InvalidArgumentError("render_markdown needs Markdown text (a str).")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    headings: list[Heading] = []
    seen: dict[str, int] = {}
    title = ""
    para: list[str] = []
    i = 0

    def flush() -> None:
        if para:
            out.append(f"<p>{_inline(' '.join(s.strip() for s in para), link_base)}</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        fence = _FENCE.match(line)
        if fence:
            flush()
            marker, lang = fence.group(1), fence.group(2)
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].startswith(marker):
                body.append(lines[i])
                i += 1
            i += 1
            cls = f' class="lang-{html.escape(lang.lower(), quote=True)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(body), quote=False)}</code></pre>")
            continue
        heading = _HEADING.match(line)
        if heading:
            flush()
            level, raw = len(heading.group(1)), heading.group(2)
            if level == 1 and skip_title and not title and not headings:
                title = _plain(raw)
                i += 1
                continue
            base = slugify(raw) or "section"
            n = seen.get(base, 0)
            seen[base] = n + 1
            anchor = base if n == 0 else f"{base}-{n}"
            headings.append(Heading(level, anchor, _plain(raw)))
            out.append(f'<h{level} id="{html.escape(anchor, quote=True)}">{_inline(raw, link_base)}</h{level}>')
            i += 1
            continue
        if not line.strip():
            flush()
            i += 1
            continue
        if _RULE.match(line) and not para:
            out.append("<hr>")
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and _TABLE_SEP.match(lines[i + 1]):
            flush()
            head = _cells(line)
            rows: list[list[str]] = []
            i += 2
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append(_cells(lines[i]))
                i += 1
            parts = ["<div class=\"table-wrap\"><table><thead><tr>"]
            parts += [f"<th>{_inline(c, link_base)}</th>" for c in head]
            parts.append("</tr></thead><tbody>")
            for row in rows:
                row = (row + [""] * len(head))[: len(head)]
                parts.append("<tr>" + "".join(f"<td>{_inline(c, link_base)}</td>" for c in row) + "</tr>")
            parts.append("</tbody></table></div>")
            out.append("".join(parts))
            continue
        if line.startswith(">"):
            flush()
            quote: list[str] = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i][1:].lstrip())
                i += 1
            inner = render_markdown("\n".join(quote), link_base=link_base, skip_title=False)
            out.append(f"<blockquote>{inner.html}</blockquote>")
            continue
        item = _BULLET.match(line) or _NUMBER.match(line)
        if item and not para:
            tag = "ul" if _BULLET.match(line) else "ol"
            items: list[str] = []
            while i < len(lines):
                m = (_BULLET if tag == "ul" else _NUMBER).match(lines[i])
                if m:
                    items.append(m.group(2))
                elif lines[i].strip() and lines[i][:1] in (" ", "\t") and items:
                    items[-1] += " " + lines[i].strip()
                else:
                    break
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(t, link_base)}</li>" for t in items) + f"</{tag}>")
            continue
        para.append(line)
        i += 1
    flush()
    return Rendered("\n".join(out), headings, title)
