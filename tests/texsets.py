r"""Works out sets that are written in TeX, such as ``A \cap \overline{B}`` or ``\{1, 2\} \setminus \{2\}``, with nothing but Python's own sets.

A set is a ``frozenset``, a pair a ``tuple``, and a letter that nobody has explained stands for itself. ``value(r"(A \cup B) \setminus C", {...})``
gives a set, a size or, with a sign such as ``\in`` or ``=`` in it, true or false.
"""
import itertools
import re

_TOKEN = re.compile(r"\s*(\\[a-zA-Z]+|\\[{},;]|\d+|.)")
_JOIN = {
    "\\cap": lambda a, b: a & b, "\\cup": lambda a, b: a | b, "\\setminus": lambda a, b: a - b, "\\triangle": lambda a, b: a ^ b,
    "\\times": lambda a, b: frozenset(itertools.product(a, b)),
}
_SAY = {
    "=": lambda a, b: a == b, "\\ne": lambda a, b: a != b, "\\in": lambda a, b: a in b, "\\notin": lambda a, b: a not in b,
    "\\subseteq": lambda a, b: a <= b, "\\subset": lambda a, b: a < b,
}


class _Reader:
    def __init__(self, tex: str, env: dict):
        tex = tex.replace("\\mathbin{\\triangle}", "\\triangle").replace("\\left", "").replace("\\right", "")
        self.rest = [t for t in _TOKEN.findall(tex) if t not in ("\\,", "\\;")]
        self.env = env

    def next(self) -> str:
        return self.rest[0] if self.rest else ""

    def take(self, *wanted: str) -> str:
        t = self.rest.pop(0)
        assert not wanted or t in wanted, (t, wanted, self.rest)
        return t

    def listed(self, end: str) -> list:
        out = []
        while self.next() != end:
            out.append(self.joined())
            if self.next() == ",":
                self.take()
        self.take(end)
        return out

    def one(self):
        t = self.take()
        if t == "\\{":
            return frozenset(self.listed("\\}"))
        if t in ("\\varnothing", "\\emptyset"):
            return frozenset()
        if t == "(":
            inside = self.listed(")")
            return inside[0] if len(inside) == 1 else tuple(inside)
        if t == "\\overline":
            self.take("{")
            inside = self.joined()
            self.take("}")
            return self.env["U"] - inside
        if t == "\\mathcal":
            for sign in ("{", "P", "}", "("):
                self.take(sign)
            base = self.joined()
            self.take(")")
            return frozenset(frozenset(c) for n in range(len(base) + 1) for c in itertools.combinations(base, n))
        if t == "|":
            inside = self.joined()
            self.take("|")
            return len(inside)
        if t == "-":
            return -int(self.take())
        if t.isdigit():
            return int(t)
        assert len(t) == 1 and t.isalpha(), (t, self.rest)
        return self.env.get(t, t)

    def joined(self):
        out = self.one()
        while self.next() in _JOIN:
            out = _JOIN[self.take()](out, self.one())
        return out


def value(tex: str, env: dict | None = None):
    """What a set or a statement about sets is worth. In a chain such as ``A = B = C``, every sign has to be right."""
    reader = _Reader(tex, env or {})
    out, says = reader.joined(), []
    while reader.next() in _SAY:
        sign, before = reader.take(), out
        out = reader.joined()
        says.append(_SAY[sign](before, out))
    assert not reader.rest, (tex, reader.rest)
    return all(says) if says else out


def typed(text: str):
    """The same for what people type: ``{(1, a), (2, b)}``."""
    return value(text.replace("{", "\\{").replace("}", "\\}"))


def worlds():
    """Sets A, B and C that have a member in each of the eight parts that they can make, or in only some of them."""
    for filled in range(256):
        members = [k for k in range(8) if filled >> k & 1]
        yield {"U": frozenset(members), **{name: frozenset(k for k in members if k >> i & 1) for i, name in enumerate("ABC")}}


def always(tex: str) -> bool:
    """Whether a rule about A, B and C is true for all sets. One member for each part is enough to see that."""
    return all(value(tex, env) for env in worlds())
