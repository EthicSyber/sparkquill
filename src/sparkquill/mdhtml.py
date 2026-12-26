"""Turn the Markdown in ``docs/`` and ``academy/`` into safe HTML for the website.

Only the Markdown the docs use is supported: ATX headings, paragraphs, fenced
code blocks, pipe tables, ``-``/``*`` and numbered lists, block quotes, ``---``
rules, inline code, bold, italics and links, formulas (``$`x^2`$`` and
```` ```math ```` blocks, see :mod:`sparkquill.mathkit.tex`) and ```` ```graph ````
blocks (:mod:`sparkquill.mathkit.graph`). Every piece of text is
HTML-escaped, raw HTML in the source is shown as text, and only ``https:``,
``http:``, ``mailto:`` and ``#anchor`` links are kept. Relative links such as
``SCHEMA.md#terminal-labs`` are pointed at the file on GitHub (``link_base``),
unless ``map_link`` knows a better address. With ``picture_size``, a line that is only
``![what it shows](pictures/name.png)`` becomes a picture.

With ``extended=True`` (Academy lessons) it also renders callouts
(``> [!TIP]``), reveal blocks (``:::hint`` … ``:::``), nested and task lists,
highlighted code blocks with a label and Copy button, and runnable
``js run`` / ``html run`` blocks. Root links such as ``/tracks/x/y`` go through
``resolve_link``; links it can't resolve are reported in ``Rendered.problems``.

Heading ids follow GitHub's rule (``### `Deck`, `Question` `` becomes
``deck-question``), so anchors written for GitHub work on the site too.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Callable

from .errors import GraphError, InvalidArgumentError, MathError
from .highlight import highlight, language_label
from .mathkit.graph import parse_graph
from .mathkit.tex import plain_text, to_mathml

__all__ = ["CALLOUTS", "Heading", "REVEALS", "Rendered", "render_markdown", "slugify"]

DOCS_BASE = "https://github.com/EthicSyber/sparkquill/blob/main/docs/"

_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
_FENCE = re.compile(r"^(```+|~~~+)[ \t]*([A-Za-z0-9_+-]*)[ \t]*$")
_BULLET = re.compile(r"^([ \t]*)[-*+][ \t]+(.*)$")
_NUMBER = re.compile(r"^([ \t]*)[0-9]{1,9}[.)][ \t]+(.*)$")
_PICTURE = re.compile(r"^!\[([^\]]+)\]\(([^)\s]+)\)[ \t]*$")
_RULE = re.compile(r"^[ \t]*(?:-[ \t]*){3,}$|^[ \t]*(?:\*[ \t]*){3,}$")
_TABLE_SEP = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$")
_INLINE = re.compile(r"(`+)(.+?)\1|\*\*(.+?)\*\*|(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])|\[([^\]]+)\]\(([^)\s]+)\)|\$`([^`\n]+)`\$")
_SAFE_SCHEME = re.compile(r"^(?:https?:|mailto:)", re.IGNORECASE)
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_SLUG_DROP = re.compile(r"[^\w\- ]", re.UNICODE)
_LIST_ITEM = re.compile(r"^([ \t]*)([-*+]|[0-9]{1,9}[.)])[ \t]+(.*)$")
_CALLOUT = re.compile(r"^\[!([A-Za-z]+)\][ \t]*(.*)$")
_REVEAL = re.compile(r"^:::([a-z]+)(?:[ \t]+(.*?))?[ \t]*$")

#: Callout kinds (``> [!KIND]``) and their titles.
CALLOUTS = {
    "tip": "Tip", "note": "Note", "pitfall": "Pitfall", "warning": "Pitfall", "python": "Coming from Python",
    "interview": "Interview", "rust": "Rust side note", "challenge": "Challenge", "check": "Self-check",
    "project": "Project", "hint": "Helpful hint",
}
#: Reveal kinds (``:::kind Optional title``) and their default titles.
REVEALS = {"hint": "Hint", "solution": "Show solution", "answer": "Show answer", "details": "Details"}
RUN_LANGS = {"js": "js", "javascript": "js", "html": "html"}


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
    problems: list[str] = field(default_factory=list)
    plain: str = ""
    sections: list["Section"] = field(default_factory=list)


@dataclass(frozen=True)
class Section:
    """One ``##`` section for search: its prose, and the distinct names in its code blocks.

    ``anchor`` and ``title`` are empty for the text before the first ``##`` heading.
    """

    anchor: str
    title: str
    text: str
    code: str = ""


def slugify(text: str) -> str:
    """GitHub's heading anchor: lower case, punctuation dropped, spaces to hyphens."""
    plain = re.sub(r"`|\*\*|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", text)
    return _SLUG_DROP.sub("", plain.strip().lower()).replace(" ", "-")


def _plain(text: str) -> str:
    """Heading text without Markdown marks, for the contents list."""
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", plain_text(text)).replace("`", "").replace("**", "")


@dataclass
class _Ctx:
    link_base: str
    extended: bool
    resolve_link: Callable[[str], str | None] | None
    problems: list[str]
    seen: dict[str, int]
    headings: list[Heading]
    plain: list[str]
    marks: list[tuple[int, Heading]] = field(default_factory=list)
    code_at: set[int] = field(default_factory=set)
    map_link: Callable[[str], str | None] | None = None
    picture_size: Callable[[str], tuple[int, int] | None] | None = None


def _href(target: str, ctx: _Ctx) -> str | None:
    mapped = ctx.map_link(target) if ctx.map_link else None
    if mapped is not None:
        return mapped
    if target.startswith("#"):
        return target
    if _SAFE_SCHEME.match(target):
        return target
    if ctx.resolve_link is not None and target.startswith("/") and not target.startswith("//"):
        resolved = ctx.resolve_link(target)
        if resolved is None:
            ctx.problems.append(f"link to {target} does not match any page")
        return resolved
    if _SCHEME.match(target) or target.startswith(("/", "\\")) or ".." in target:
        if ctx.extended:
            ctx.problems.append(f"link to {target} is not allowed")
        return None
    return ctx.link_base + target


def _formula(tex: str, ctx: _Ctx, display: bool = False) -> str:
    """The formula as MathML. One that can't be read is reported, and shown as code."""
    try:
        return to_mathml(tex, display)
    except MathError as err:
        ctx.problems.append(f"formula {tex.strip()}: {err.message}")
        return f"<code>{html.escape(tex, quote=False)}</code>"


def _graph(body: str, ctx: _Ctx) -> str:
    """The graph in words, with its lines for ``ui/graph.js`` to draw."""
    try:
        graph = parse_graph(body)
    except GraphError as err:
        ctx.problems.append("graph: " + "; ".join(f"{i['path']}: {i['message']}" for i in err.issues[:3]) if err.issues else err.message)
        return f"<pre><code>{html.escape(body, quote=False)}</code></pre>"
    ctx.plain.append(" ".join(filter(None, (graph["title"], graph["alt"]))))
    title = f'<figcaption class="graph__title">{html.escape(graph["title"], quote=False)}</figcaption>' if graph["title"] else ""
    return (f'<figure class="graph" data-graph="{html.escape(body, quote=True)}">{title}'
            f'<p class="graph__alt">{html.escape(graph["alt"], quote=False)}</p></figure>')


def _inline(text: str, ctx: _Ctx) -> str:
    out: list[str] = []
    pos = 0
    for m in _INLINE.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        if m.group(1):
            out.append(f"<code>{html.escape(m.group(2).strip() or m.group(2), quote=False)}</code>")
        elif m.group(7) is not None:
            out.append(_formula(m.group(7), ctx))
        elif m.group(3) is not None:
            out.append(f"<strong>{_inline(m.group(3), ctx)}</strong>")
        elif m.group(4) is not None:
            out.append(f"<em>{_inline(m.group(4), ctx)}</em>")
        else:
            href = _href(m.group(6), ctx)
            label = _inline(m.group(5), ctx)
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


def _code_block(info: str, body: str, ctx: _Ctx) -> str:
    parts = info.split()
    lang = parts[0].lower() if parts else ""
    if lang == "math":
        ctx.plain.append(plain_text(f"$`{' '.join(body.split())}`$"))
        return f'<div class="math-block" tabindex="0" role="group" aria-label="Formula">{_formula(body, ctx, True)}</div>'
    if lang == "graph":
        return _graph(body, ctx)
    if not ctx.extended:
        cls = f' class="lang-{html.escape(lang, quote=True)}"' if lang else ""
        return f"<pre><code{cls}>{html.escape(body, quote=False)}</code></pre>"
    ctx.code_at.add(len(ctx.plain))
    ctx.plain.append(body)
    run = RUN_LANGS.get(lang) if "run" in parts[1:] else None
    if "run" in parts[1:] and run is None:
        ctx.problems.append(f"```{info}: only js and html blocks can run")
    label = html.escape(language_label(lang), quote=False)
    code = highlight(body, lang)
    lang_cls = f' class="lang-{html.escape(lang, quote=True)}"' if lang else ""
    copy = '<button type="button" class="code__btn" data-copy>Copy</button>'
    if run is None:
        return (f'<div class="code"><div class="code__bar"><span class="code__lang">{label}</span>'
                f'<span class="code__actions">{copy}</span></div>'
                f'<pre tabindex="0"><code{lang_cls}>{code}</code></pre></div>')
    return (f'<div class="code code--run" data-run="{run}"><div class="code__bar">'
            f'<span class="code__lang">{label} · runnable</span><span class="code__actions">'
            '<button type="button" class="code__btn code__btn--run" data-run-btn hidden>&#x25B6; Run</button>'
            '<button type="button" class="code__btn" data-edit hidden>Edit</button>'
            f'{copy}</span></div><pre tabindex="0"><code{lang_cls}>{code}</code></pre>'
            '<div class="run-output" hidden></div></div>')


def _open_list(line: str) -> str:
    """The tag that starts a list. A numbered list that goes on after some text keeps its numbers."""
    number = re.match(r"\s*(\d+)", line)
    if not number:
        return "<ul>"
    return "<ol>" if int(number.group(1)) == 1 else f'<ol start="{int(number.group(1))}">'


def _list(lines: list[str], i: int, ctx: _Ctx) -> tuple[str, int]:
    """Render a (possibly nested) list starting at ``lines[i]``."""
    items: list[tuple[int, bool, str]] = []
    opening = _open_list(lines[i])
    while i < len(lines):
        m = _LIST_ITEM.match(lines[i])
        if m:
            indent = len(m.group(1).expandtabs(4))
            items.append((indent, m.group(2)[0].isdigit(), m.group(3)))
        elif lines[i].strip() and lines[i][:1] in (" ", "\t") and items:
            last = items[-1]
            items[-1] = (last[0], last[1], last[2] + " " + lines[i].strip())
        else:
            break
        i += 1
    pos = 0

    def item_html(text: str) -> str:
        box = ""
        if text.startswith("[ ] "):
            box, text = '<span class="task" aria-label="to do">&#x2610;</span> ', text[4:]
        elif text[:4].lower() == "[x] ":
            box, text = '<span class="task task--done" aria-label="done">&#x2611;</span> ', text[4:]
        ctx.plain.append(text)
        return box + _inline(text, ctx)

    def build(indent: int) -> str:
        nonlocal pos
        tag = "ol" if items[pos][1] else "ul"
        out = [opening if pos == 0 else f"<{tag}>"]
        while pos < len(items) and items[pos][0] >= indent:
            depth, _, text = items[pos]
            if depth > indent:
                out.append(build(depth))
                continue
            out.append("<li>" + item_html(text))
            pos += 1
            if pos < len(items) and items[pos][0] > indent:
                out.append(build(items[pos][0]))
            out.append("</li>")
        out.append(f"</{tag}>")
        return "".join(out)

    return build(items[0][0]), i


def _interrupts(line: str) -> bool:
    """A bullet, or a numbered item starting at 1, can start a list straight after a paragraph line
    (as in CommonMark), so a callout like "Build this:" followed by "1. ..." gets a real list."""
    m = _LIST_ITEM.match(line)
    return bool(m) and not m.group(1) and m.group(2) in ("-", "*", "+", "1.", "1)") and bool(m.group(3).strip())


def _blocks(lines: list[str], ctx: _Ctx, title_slot: list[str] | None) -> str:
    out: list[str] = []
    para: list[str] = []
    i = 0

    def flush() -> None:
        if para:
            text = " ".join(s.strip() for s in para)
            ctx.plain.append(text)
            out.append(f"<p>{_inline(text, ctx)}</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        fence = _FENCE.match(line) or (ctx.extended and re.match(r"^(```+|~~~+)[ \t]*([A-Za-z0-9_+#-]*(?:[ \t]+[a-z]+)*)[ \t]*$", line))
        if fence:
            flush()
            marker, info = fence.group(1), fence.group(2)
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].startswith(marker):
                body.append(lines[i])
                i += 1
            if i >= len(lines) and ctx.extended:
                ctx.problems.append(f"code block {marker}{info} is never closed")
            i += 1
            out.append(_code_block(info, "\n".join(body), ctx))
            continue
        reveal = _REVEAL.match(line.strip()) if ctx.extended else None
        if reveal:
            flush()
            kind, custom = reveal.group(1), reveal.group(2)
            inner: list[str] = []
            in_fence = False
            i += 1
            while i < len(lines):
                t = lines[i].strip()
                if t.startswith(("```", "~~~")):
                    in_fence = not in_fence
                if not in_fence and t == ":::":
                    break
                inner.append(lines[i])
                i += 1
            if i >= len(lines):
                ctx.problems.append(f":::{kind} block is never closed")
            i += 1
            if kind not in REVEALS:
                ctx.problems.append(f":::{kind} is not a reveal kind ({', '.join(sorted(REVEALS))})")
            summary = _inline(custom, ctx) if custom else html.escape(REVEALS.get(kind, kind), quote=False)
            out.append(f'<details class="reveal reveal--{html.escape(kind, quote=True)}"><summary>{summary}</summary>'
                       f'<div class="reveal__body">{_blocks(inner, ctx, None)}</div></details>')
            continue
        heading = _HEADING.match(line)
        if heading:
            flush()
            level, raw = len(heading.group(1)), heading.group(2)
            if level == 1 and title_slot is not None and not title_slot and not ctx.headings:
                title_slot.append(_plain(raw))
                i += 1
                continue
            base = slugify(raw) or "section"
            n = ctx.seen.get(base, 0)
            ctx.seen[base] = n + 1
            anchor = base if n == 0 else f"{base}-{n}"
            ctx.headings.append(Heading(level, anchor, _plain(raw)))
            if level == 2:
                ctx.marks.append((len(ctx.plain) + 1, ctx.headings[-1]))
            ctx.plain.append(_plain(raw))
            out.append(f'<h{level} id="{html.escape(anchor, quote=True)}">{_inline(raw, ctx)}</h{level}>')
            i += 1
            continue
        if not line.strip():
            flush()
            i += 1
            continue
        picture = _PICTURE.match(line) if ctx.picture_size and not para else None
        if picture:
            alt, target = picture.groups()
            size = ctx.picture_size(target)
            if size is None:
                ctx.problems.append(f"picture {target} is missing or not a PNG")
            else:
                ctx.plain.append(alt)
                out.append(f'<p class="doc-picture"><img src="{html.escape(target, quote=True)}" alt="{html.escape(alt, quote=True)}" '
                           f'width="{size[0]}" height="{size[1]}" loading="lazy"></p>')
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
            parts += [f"<th>{_inline(c, ctx)}</th>" if c else "<td></td>" for c in head]  # an empty corner is no heading
            parts.append("</tr></thead><tbody>")
            for row in rows:
                row = (row + [""] * len(head))[: len(head)]
                if ctx.extended:
                    ctx.plain.append(" ".join(row))
                parts.append("<tr>" + "".join(f"<td>{_inline(c, ctx)}</td>" for c in row) + "</tr>")
            parts.append("</tbody></table></div>")
            out.append("".join(parts))
            continue
        if line.startswith(">"):
            flush()
            quote: list[str] = []
            while i < len(lines) and lines[i].startswith(">"):
                q = lines[i][1:]
                quote.append(q[1:] if ctx.extended and q.startswith(" ") else (q if ctx.extended else q.lstrip()))
                i += 1
            callout = _CALLOUT.match(quote[0].strip()) if ctx.extended and quote else None
            if callout:
                kind = callout.group(1).lower()
                if kind not in CALLOUTS:
                    ctx.problems.append(f"[!{callout.group(1)}] is not a callout kind ({', '.join(sorted(CALLOUTS))})")
                rest = [callout.group(2)] + quote[1:]
                label = html.escape(CALLOUTS.get(kind, callout.group(1)), quote=False)
                out.append(f'<div class="callout callout--{html.escape(kind, quote=True)}" role="note">'
                           f'<p class="callout__title">{label}</p>{_blocks(rest, ctx, None)}</div>')
            else:
                out.append(f"<blockquote>{_blocks(quote, ctx, None)}</blockquote>")
            continue
        item = _BULLET.match(line) or _NUMBER.match(line)
        if item and para and ctx.extended and _interrupts(line):
            flush()
        if item and not para:
            if ctx.extended:
                rendered, i = _list(lines, i, ctx)
                out.append(rendered)
                continue
            tag, opening = "ul" if _BULLET.match(line) else "ol", _open_list(line)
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
            out.append(opening + "".join(f"<li>{_inline(t, ctx)}</li>" for t in items) + f"</{tag}>")
            continue
        para.append(line)
        i += 1
    flush()
    return "\n".join(out)


def render_markdown(text: str, *, link_base: str = DOCS_BASE, skip_title: bool = True, extended: bool = False,
                    resolve_link: Callable[[str], str | None] | None = None,
                    map_link: Callable[[str], str | None] | None = None,
                    picture_size: Callable[[str], tuple[int, int] | None] | None = None) -> Rendered:
    """Render ``text`` to HTML. With ``skip_title`` the first ``#`` heading becomes ``Rendered.title`` instead.

    ``extended`` turns on the Academy syntax (see the module docstring). ``resolve_link`` maps root links
    such as ``/tracks/x/y`` to an href, or returns ``None`` to report the link in ``Rendered.problems``.
    ``map_link`` may give any link another address (``None`` leaves it alone). ``picture_size`` turns pictures on: it gets
    the address of one and returns its width and height, or ``None`` when it is missing.
    """
    if not isinstance(text, str):
        raise InvalidArgumentError("render_markdown needs Markdown text (a str).")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ctx = _Ctx(link_base, extended, resolve_link, [], {}, [], [], map_link=map_link, picture_size=picture_size)
    title: list[str] = []
    body = _blocks(lines, ctx, title if skip_title else None)
    return Rendered(body, ctx.headings, title[0] if title else "", ctx.problems, " ".join(ctx.plain), _sections(ctx))


_INLINE_CODE = re.compile(r"(`+)(.+?)\1")
_INLINE_MARKS = re.compile(r"!?\[([^\]]*)\]\([^)]*\)|\*\*|(?<![\w*])\*(?=[^\s*])|(?<=[^\s*])\*(?![\w*])")
_SPACES = re.compile(r"\s+")
_CODE_WORD = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*(?:[.:-][A-Za-z_$][A-Za-z0-9_$]*)*")


def search_text(text: str) -> str:
    """``text`` without Markdown marks: links reduced to their words, emphasis and backticks dropped
    (inline code is kept as written) and whitespace collapsed."""
    out: list[str] = []
    pos = 0
    text = plain_text(text)
    for m in _INLINE_CODE.finditer(text):
        out.append(_INLINE_MARKS.sub(lambda k: k.group(1) or "", text[pos:m.start()]))
        out.append(m.group(2))
        pos = m.end()
    out.append(_INLINE_MARKS.sub(lambda k: k.group(1) or "", text[pos:]))
    return _SPACES.sub(" ", "".join(out)).strip()


def _sections(ctx: _Ctx) -> list[Section]:
    starts = [(0, Heading(2, "", ""))] + ctx.marks
    out: list[Section] = []
    for n, (start, heading) in enumerate(starts):
        end = starts[n + 1][0] - 1 if n + 1 < len(starts) else len(ctx.plain)
        span = range(start, end)
        text = search_text(" ".join(ctx.plain[i] for i in span if i not in ctx.code_at))
        words: dict[str, None] = {}
        for i in span:
            if i in ctx.code_at:
                words.update((w, None) for w in _CODE_WORD.findall(ctx.plain[i]) if len(w) > 2)
        if text or words or heading.id:
            out.append(Section(heading.id, heading.text, text, " ".join(words)))
    return out
