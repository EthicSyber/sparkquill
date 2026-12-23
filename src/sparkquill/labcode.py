"""Code over several lines in a lab: when the shell asks for more, and whether two Python blocks are the same.

Mirrored by ``web/assets/js/core/labcode.js``; ``tests/fixtures/labs/code.json`` keeps them in step.
Nothing here runs code. It only looks at brackets, quotes, block words and indentation.
"""
from __future__ import annotations

import re

from .matching import code_key, trim

#: What each shell shows in front of the next line of an unfinished command.
CONTINUATION = {"python": "... ", "csharp": "* ", "rust": ".. ", "javascript": "... ", "go": "..... ",
                "bash": "> ", "zsh": "> ", "powershell": ">> "}
_OPEN = {"(": ")", "[": "]", "{": "}"}
_SHELL_BLOCKS = {"for": "done", "while": "done", "until": "done", "select": "done", "if": "fi", "case": "esac"}
_LINE_COMMENT = {"python": "#", "powershell": "#", "csharp": "//", "rust": "//", "javascript": "//", "go": "//"}
#: Text between backticks may run over several lines.
_BACKTICKS = ("javascript", "go")
_CHAR = re.compile(r"'(?:\\[^\n]{1,9}|[^\\\n])'")
_HEAD = re.compile(r"(async def|async for|async with|def|class|[a-z]+)")
_BLANKS = " \t"
_LINE_END = re.compile(r";(?=[ \t]*(?:[\n}]|$))")
_DOUBLE_QUOTED = re.compile(r"\"([^\"'`\\\n]*)\"")
_ONE_PARAMETER = re.compile(r"\([ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*\)[ \t]*=>")


def _strip_code(shell: str, text: str) -> tuple[str, bool]:
    """``text`` with quoted text and comments blanked out, and whether a long quote is still open."""
    out: list[str] = []
    i, n = 0, len(text)
    comment = _LINE_COMMENT.get(shell)
    triples = ('"""', "'''") if shell == "python" else ()
    while i < n:
        ch = text[i]
        if comment and text.startswith(comment, i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        triple = next((t for t in triples if text.startswith(t, i)), None)
        if triple:
            end = text.find(triple, i + 3)
            if end < 0:
                return "".join(out), True
            out.append("_")
            i = end + 3
            continue
        if ch == "`" and shell in _BACKTICKS:
            end = i + 1
            while end < n and text[end] != "`":
                end += 2 if text[end] == "\\" and shell == "javascript" else 1
            if end >= n:
                return "".join(out), True
            out.append("_")
            i = end + 1
            continue
        if ch == '"' or (ch == "'" and shell != "rust" and shell != "csharp"):
            j = i + 1
            while j < n and text[j] != ch and text[j] != "\n":
                j += 2 if text[j] == "\\" and shell != "powershell" else 1
            out.append("_")
            i = j + 1
            continue
        if ch == "'":
            m = _CHAR.match(text, i)
            if m:
                out.append("_")
                i = m.end()
                continue
        out.append(ch)
        i += 1
    return "".join(out), False


def _open_brackets(code: str) -> int:
    depth = 0
    for ch in code:
        if ch in _OPEN:
            depth += 1
        elif ch in ")]}":
            depth -= 1
    return depth


def needs_more(shell: str, text: str) -> bool:
    """Whether the shell waits for another line after ``text``. An empty line always ends it."""
    if shell not in CONTINUATION or not trim(text):
        return False
    lines = text.split("\n")
    if len(lines) > 1 and not trim(lines[-1]):
        return False
    if shell in ("bash", "zsh"):
        words = re.sub(r"'[^']*'|\"[^\"]*\"", "_", text)
        words = re.sub(r"([;\n]|&&|\|\|)", r" ; ", words)
        depth = 0
        start = True
        for word in words.split():
            if start and word in _SHELL_BLOCKS:
                depth += 1
            elif start and word in ("done", "fi", "esac"):
                depth -= 1
            elif start and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\(\)", word):
                continue
            elif start and word == "{":
                depth += 1
            elif start and word == "}":
                depth -= 1
            start = word in (";", "do", "then", "else", "{", "|", "!")
        return depth > 0 or bool(re.search(r"(?:&&|\|)[ \t]*$", text))
    code, open_quote = _strip_code(shell, text)
    if open_quote or _open_brackets(code) > 0:
        return True
    if shell == "powershell":
        return bool(re.search(r"\|[ \t]*$", code))
    if shell == "python":
        return any(line.rstrip(_BLANKS).endswith(":") for line in code.split("\n"))
    return False


def plain_code(shell: str, text: str) -> str:
    """JavaScript or Go code without the choices that change nothing, so two ways to write it compare equal.

    Semicolons at the end of a line go. In JavaScript, so do the brackets around a single arrow
    function parameter, and double quotes become single ones.
    """
    if shell in ("javascript", "go"):
        text = _LINE_END.sub("", text)
    if shell == "javascript":
        text = _ONE_PARAMETER.sub(r"\1 =>", _DOUBLE_QUOTED.sub(r"'\1'", text))
    return text


def _head(line: str) -> str:
    word = _HEAD.match(line)
    name = word.group(1).replace("async ", "") if word else ""
    return {"def": "function definition", "class": "class definition"}.get(name, f"'{name}' statement")


def _python_lines(text: str) -> tuple[list[tuple[int, str]], str]:
    """``(depth, code)`` for each line of a Python block, and the error Python gives for bad indentation."""
    rows: list[tuple[int, str]] = []
    stack = [0]
    head: tuple[str, int] | None = None
    bracket = 0
    quoted = False
    for number, raw in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        line = raw.replace("\t", "        ").rstrip(" ")
        body = line.lstrip(" ")
        if quoted:  # inside a long quote everything counts, spaces too
            rows[-1] = (rows[-1][0], rows[-1][1] + "\n" + raw)
        elif not _strip_code("python", body)[0].strip(" ") and not body.startswith(('"""', "'''")):
            continue  # empty, or only a comment
        elif bracket > 0:  # the line goes on inside brackets: its indentation means nothing
            rows[-1] = (rows[-1][0], rows[-1][1] + " " + body)
        else:
            width = len(line) - len(body)

            def wrong(why: str, *, number: int = number, body: str = body) -> str:
                return f'  File "<stdin>", line {number}\n    {body}\nIndentationError: {why}'
            if head and width <= stack[-1]:
                return rows, wrong(f"expected an indented block after {head[0]} on line {head[1]}")
            if not head and width > stack[-1]:
                return rows, wrong("unexpected indent")
            if width > stack[-1]:
                stack.append(width)
            while width < stack[-1]:
                stack.pop()
            if width != stack[-1]:
                return rows, wrong("unindent does not match any outer indentation level")
            rows.append((len(stack) - 1, body))
        code, quoted = _strip_code("python", rows[-1][1])
        code = code.rstrip(" ")
        bracket = _open_brackets(code)
        head = (_head(rows[-1][1]), number) if bracket <= 0 and code.endswith(":") else None
    return rows, ""


def indent_problem(text: str) -> str:
    """The IndentationError Python prints for a block, or an empty string."""
    return _python_lines(text)[1]


def same_block(typed: str, accepted: str, case_sensitive: bool = True) -> bool:
    """Whether two Python blocks have the same lines at the same depth. Spacing and comments don't matter."""
    a, wrong_a = _python_lines(typed)
    b, wrong_b = _python_lines(accepted)
    if wrong_a or wrong_b or len(a) != len(b):
        return False

    def key(rows: list[tuple[int, str]]) -> list[tuple[int, str]]:
        keys = [(depth, code_key(_uncomment(line))) for depth, line in rows]
        return keys if case_sensitive else [(d, k.lower()) for d, k in keys]
    return key(a) == key(b)


def _uncomment(line: str) -> str:
    """A line of Python without the comment at its end."""
    quote = ""
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == "#":
            return line[:i]
        i += 1
    return line


__all__ = ["CONTINUATION", "indent_problem", "needs_more", "plain_code", "same_block"]
