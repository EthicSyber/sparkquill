"""Works out statements that are written in TeX, such as ``p \\to \\neg q``, without SparkQuill.

``holds`` says whether a statement is true for given letters, and ``column`` gives its column in a truth table.
Like in the lessons, "not" comes first, then "and", then "or", and the arrows come last.
"""
import itertools
import re

SIGNS = {"land": "and", "lor": "or", "oplus": "xor", "to": "to", "leftrightarrow": "same", "neg": "not"}
WORDS = {" and ": r" \land ", " or ": r" \lor ", "<->": r"\leftrightarrow", "->": r"\to", "not ": r"\neg "}
LEVELS = ("same", "to", "xor", "or", "and")
DO = {"same": lambda a, b: a == b, "to": lambda a, b: b or not a, "xor": lambda a, b: a != b, "or": lambda a, b: a or b, "and": lambda a, b: a and b}


def is_logic(tex: str) -> bool:
    return bool(re.fullmatch(r"(?:\\(?:land|lor|oplus|to|leftrightarrow|neg)(?![a-z])|[a-z()\s])+", tex))


def typed(text: str) -> str:
    """A statement as you type it, as TeX."""
    for word, sign in WORDS.items():
        text = text.replace(word, sign)
    return text


def tokens(tex: str) -> list[str]:
    assert is_logic(tex), tex
    return [SIGNS.get(t.strip("\\"), t) for t in re.findall(r"\\[a-z]+|[a-z()]", tex)]


def names(tex: str) -> list[str]:
    return sorted({t for t in tokens(tex) if len(t) == 1 and t.isalpha()})


def holds(tex: str, row: dict) -> bool:
    left = tokens(tex)

    def part(level: int) -> bool:
        if level < len(LEVELS):
            found = part(level + 1)
            while left and left[0] == LEVELS[level]:
                left.pop(0)
                other = part(level + 1)
                found = DO[LEVELS[level]](found, other)
            return found
        token = left.pop(0)
        if token == "not":
            return not part(level)
        if token == "(":
            inner = part(0)
            assert left.pop(0) == ")", tex
            return inner
        return row[token]
    found = part(0)
    assert not left, tex
    return found


def rows(letters) -> list[dict]:
    """Every case, in the order of the lessons: TT, TF, FT, FF."""
    return [dict(zip(letters, case)) for case in itertools.product((True, False), repeat=len(letters))]


def column(tex: str, letters=None) -> list[bool]:
    return [holds(tex, row) for row in rows(letters or names(tex))]


def same(a: str, b: str) -> bool:
    letters = sorted({*names(a), *names(b)})
    return column(a, letters) == column(b, letters)
