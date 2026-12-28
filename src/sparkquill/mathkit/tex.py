r"""Showing math on a page: a safe part of LaTeX turned into MathML, which every browser draws by itself.

Mirrors ``web/assets/js/core/math/tex.js``. In Markdown and in questions, math goes between ``$``` and ``` `$ ``, as on GitHub:
``$`\frac{1}{2}`$``. A block with the label ``math`` puts it on lines of its own. :func:`to_mathml` writes MathML, and
:func:`to_plain` plain text for the terminal and for search. Anything that isn't known is a :class:`MathSyntaxError`:
nothing is guessed, and nothing in the text can become HTML.

A node is ``(tag, attributes, children)``, where children is a list of nodes, or the text of ``mi``, ``mn``, ``mo`` and ``mtext``.
"""
from __future__ import annotations

import html
import re

from ..errors import MathLimitError, MathSyntaxError

MAX_TEX = 2000
MAX_NEST = 40

LETTERS = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ",
    "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ",
    "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω", "infty": "∞", "emptyset": "∅",
    "varnothing": "∅", "partial": "∂", "nabla": "∇", "triangle": "△", "square": "□", "ell": "ℓ", "aleph": "ℵ", "hbar": "ℏ", "Re": "ℜ", "Im": "ℑ",
}
SIGNS = {
    "cdot": "⋅", "times": "×", "div": "÷", "pm": "±", "mp": "∓", "ast": "∗", "circ": "∘", "bullet": "∙", "oplus": "⊕", "otimes": "⊗",
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠", "approx": "≈", "equiv": "≡", "sim": "∼", "simeq": "≃",
    "cong": "≅", "propto": "∝", "ll": "≪", "gg": "≫", "mid": "∣", "nmid": "∤", "parallel": "∥", "perp": "⊥",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "leftrightarrow": "↔", "Rightarrow": "⇒", "implies": "⟹", "Leftarrow": "⇐",
    "Leftrightarrow": "⇔", "iff": "⟺", "mapsto": "↦", "uparrow": "↑", "downarrow": "↓",
    "in": "∈", "notin": "∉", "ni": "∋", "subset": "⊂", "subseteq": "⊆", "supset": "⊃", "supseteq": "⊇", "cup": "∪", "cap": "∩",
    "setminus": "∖", "forall": "∀", "exists": "∃", "neg": "¬", "lnot": "¬", "land": "∧", "wedge": "∧", "lor": "∨", "vee": "∨",
    "therefore": "∴", "because": "∵", "angle": "∠", "ldots": "…", "dots": "…", "cdots": "⋯", "vdots": "⋮", "ddots": "⋱",
    "colon": ":", "prime": "′", "degree": "°", "%": "%", "$": "$", "#": "#", "&": "&", "_": "_", "checkmark": "✓",
}
BIG = {"sum": "∑", "prod": "∏", "bigcup": "⋃", "bigcap": "⋂", "int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮"}
NAMED = ("sin", "cos", "tan", "sec", "csc", "cot", "sinh", "cosh", "tanh", "arcsin", "arccos", "arctan", "ln", "log", "exp", "det",
         "dim", "ker", "gcd", "deg", "arg", "hom", "Pr", "lim", "max", "min", "sup", "inf")
UNDER = ("lim", "max", "min", "sup", "inf", "gcd", "det", "Pr")
SPACES = {",": "0.1667em", ":": "0.2222em", ";": "0.2778em", "!": "-0.1667em", " ": "0.25em", "quad": "1em", "qquad": "2em"}
ACCENTS = {"vec": "→", "hat": "^", "bar": "¯", "tilde": "~", "dot": "˙", "ddot": "¨", "overline": "¯", "underline": "_", "overrightarrow": "→", "overleftrightarrow": "↔"}
#: What \not makes of the sign after it.
CROSSED = {
    "=": "≠", "<": "≮", ">": "≯", "\\equiv": "≢", "\\mid": "∤", "\\in": "∉", "\\subset": "⊄", "\\subseteq": "⊈", "\\sim": "≁", "\\approx": "≉", "\\cong": "≇", "\\parallel": "∦",
}
FENCES = {"(": "(", ")": ")", "[": "[", "]": "]", "|": "|", ".": "", "\\{": "{", "\\}": "}", "\\|": "‖", "\\langle": "⟨", "\\rangle": "⟩",
          "\\lfloor": "⌊", "\\rfloor": "⌋", "\\lceil": "⌈", "\\rceil": "⌉", "/": "/", "\\lbrace": "{", "\\rbrace": "}", "\\vert": "|"}
DOUBLE = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ", "P": "ℙ", "F": "𝔽", "E": "𝔼", "H": "ℍ"}
SCRIPT = {"B": "ℬ", "E": "ℰ", "F": "ℱ", "H": "ℋ", "I": "ℐ", "L": "ℒ", "M": "ℳ", "R": "ℛ"}   # the other capitals stand in a row in Unicode
TABLES = {"matrix": ("", ""), "pmatrix": ("(", ")"), "bmatrix": ("[", "]"), "vmatrix": ("|", "|"), "cases": ("{", ""), "aligned": ("", "")}
_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|[0-9]+(?:\.[0-9]+)?|[ \t\r\n]+|.", re.DOTALL)
_OPEN, _SHUT = "([{⟨⌊⌈", ")]}⟩⌋⌉!′°%"


def _row(nodes: list) -> tuple:
    return nodes[0] if len(nodes) == 1 else ("mrow", {}, nodes)


def _mo(sign: str, **attrs: str) -> tuple:
    return ("mo", attrs, sign)


class _Tex:
    def __init__(self, text: str):
        self.toks = _TOKEN.findall(text)
        self.at = 0
        self.depth = 0

    def fail(self, message: str, hint: str = "") -> MathSyntaxError:
        return MathSyntaxError(message, hint=hint or None)

    def skip(self) -> None:
        while self.at < len(self.toks) and self.toks[self.at].strip(" \t\r\n") == "":
            self.at += 1

    def peek(self) -> str:
        self.skip()
        return self.toks[self.at] if self.at < len(self.toks) else ""

    def take(self) -> str:
        t = self.peek()
        self.at += 1
        return t

    def row(self, *ends: str) -> list:
        """Nodes up to one of ``ends``, which is left alone."""
        self.depth += 1
        if self.depth > MAX_NEST:
            raise MathLimitError("That formula has too many parts inside each other.")
        out: list = []
        bars: list[int] = []  # places of | signs that wait for their partner
        while True:
            t = self.peek()
            if t in ends:
                break
            if t == "":
                raise self.fail(f"{' or '.join(e for e in ends if e)} is missing at the end of the formula.")
            node = self.scripts()
            if node is None:
                continue
            before = out[-1] if out else None
            starts = before is None or bars[-1:] == [len(out) - 1] or before[0] == "mspace" or before[0] == "mtext" and before[2][-1:] == "\u00a0" or (
                before[0] == "mo" and before[2] not in (")", "]", "}", "!", "′", "%", "°", "|", "…", "⟩", "⌋", "⌉"))
            if before and starts and node[0] == "mo" and node[2] in ("-", "−", "+", "±", "∓"):
                node = _mo(node[2], form="prefix")
            if (bar := self._bar(node)) is not None:
                if starts or not bars:
                    bars.append(len(out))
                else:  # a pair, as in |x|: no space inside
                    self._bar(out[bars.pop()])["form"] = "prefix"
                    bar["form"] = "postfix"
            if before and before[0] == "mo" and before[2] == "\u2061" and not (node[0] == "mo" and node[2] in ("(", "[", "|")) and node[0] != "mrow":
                out.append(("mspace", {"width": "0.1667em"}, []))
            elif not starts and self._function(node):  # 2 sin x, and not 2sin x
                out.append(("mspace", {"width": "0.1667em"}, []))
            out.append(node)
            if self._function(node):
                out.append(_mo("\u2061"))
        self.depth -= 1
        if out and out[-1][0] == "mo" and out[-1][2] == "\u2061":
            out.pop()
        return out

    @staticmethod
    def _bar(node: tuple) -> dict | None:
        """The attributes of a | sign, also one with a power."""
        while node[0] in ("msub", "msup", "msubsup"):
            node = node[2][0]
        return node[1] if node[0] == "mo" and node[2] == "|" else None

    @staticmethod
    def _function(node: tuple) -> bool:
        while node[0] in ("msub", "msup", "msubsup", "munder"):
            node = node[2][0]
        return node[0] == "mi" and len(node[2]) > 1 and node[1].get("class") == "fn" or node[0] == "mo" and node[1].get("class") == "fn"

    def scripts(self) -> tuple | None:
        base = self.atom()
        if base is None:
            return None
        low = high = None
        while True:
            t = self.peek()
            if t == "_":
                if low:
                    raise self.fail("There are two subscripts in a row.")
                self.take()
                low = self.argument()
            elif t == "^":
                if high:
                    raise self.fail("There are two powers in a row.", "Put brackets around the first: {x^2}^3.")
                self.take()
                high = self.argument()
            elif t == "'":
                n = 0
                while self.peek() == "'":
                    self.take()
                    n += 1
                if high:
                    raise self.fail("There are two powers in a row.")
                high = _mo("′" * n)
            else:
                break
        if not low and not high:
            return base
        under = base[0] == "mo" and (base[1].get("movablelimits") == "true")
        if low and high:
            return ("munderover" if under else "msubsup", {}, [base, low, high])
        if low:
            return ("munder" if under else "msub", {}, [base, low])
        return ("mover" if under else "msup", {}, [base, high])

    def argument(self) -> tuple:
        """What a command or a power applies to: one sign, or a group."""
        t = self.peek()
        if t == "":
            raise self.fail("Something is missing at the end of the formula.")
        if t == "{":
            self.take()
            out = self.row("}")
            self.take()
            return ("mrow", {}, out) if len(out) != 1 else out[0]
        if t in ("}", "^", "_", "&"):
            raise self.fail(f'Something is missing before "{t}".')
        node = self.atom()
        return ("mrow", {}, []) if node is None else node

    def words(self) -> str:
        """The plain text in the braces that follow."""
        if self.peek() != "{":
            raise self.fail("Text goes in braces, such as \\text{if}.")
        self.take()
        out = ""
        while self.at < len(self.toks) and self.toks[self.at] != "}":
            t = self.toks[self.at]
            if t == "{":
                raise self.fail("Braces can't be used inside text.")
            out += t[1:] if len(t) == 2 and t[0] == "\\" else t
            self.at += 1
        if self.at >= len(self.toks):
            raise self.fail("} is missing at the end of the formula.")
        self.at += 1
        return re.sub(r"[ \t\r\n]+", " ", out)

    def atom(self) -> tuple | None:
        t = self.take()
        c = t[0]
        if c.isascii() and c.isdigit():
            return ("mn", {}, t)
        if c.isascii() and c.isalpha():
            return ("mi", {}, t)
        if t == "{":
            out = self.row("}")
            self.take()
            return ("mrow", {}, out)
        if c == "\\":
            return self.command(t[1:])
        if t in ("(", "[", ")", "]"):
            return _mo(t, stretchy="false")
        if t == "|":
            return _mo(t, stretchy="false")
        if t == "-":
            return _mo("−")
        if t == "*":
            return _mo("∗")
        if t == "~":
            return ("mspace", {"width": "0.25em"}, [])
        if t in ("+", "=", "<", ">", "/", ",", ";", ":", "!", ".", "?", "'"):
            return _mo("′" if t == "'" else t)
        if t in ("}", "&", "^", "_"):
            raise self.fail(f'"{t}" is not expected there.')
        if not c.isascii() and c.isalpha():
            return ("mi", {}, t)
        if not c.isascii() and t in SIGNS.values():
            return _mo(t)
        raise self.fail(f'"{t}" can\'t be used in a formula.', "Use a command, such as \\cdot or \\text{...}.")

    def command(self, name: str) -> tuple | None:
        if name in LETTERS:
            return ("mi", {"mathvariant": "normal"} if name[0].isupper() or name in ("infty", "emptyset", "partial", "nabla", "triangle") else {}, LETTERS[name])
        if name in SIGNS:
            return _mo(SIGNS[name])
        if name in BIG:
            return _mo(BIG[name], **({} if "int" in name else {"movablelimits": "true"}))
        if name in NAMED:
            return _mo(name, **{"class": "fn", "movablelimits": "true"}) if name in UNDER else ("mi", {"class": "fn"}, name)
        if name in SPACES:
            return ("mspace", {"width": SPACES[name]}, [])
        if name in ("frac", "dfrac", "tfrac"):
            top = self.argument()
            return ("mfrac", {"displaystyle": "true"} if name == "dfrac" else {}, [top, self.argument()])  # \dfrac stays large in a line of text
        if name == "binom":
            top = self.argument()
            return ("mrow", {}, [_mo("("), ("mfrac", {"linethickness": "0"}, [top, self.argument()]), _mo(")")])
        if name == "sqrt":
            if self.peek() == "[":
                self.take()
                index = _row(self.row("]"))
                self.take()
                return ("mroot", {}, [self.argument(), index])
            return ("msqrt", {}, [self.argument()])
        if name in ("text", "mathrm", "textbf"):
            words = self.words()
            if name == "mathrm" and re.fullmatch(r"[A-Za-z]+", words):
                return ("mi", {"mathvariant": "normal"}, words)
            return ("mtext", {"class": "bold"} if name == "textbf" else {}, words.replace(" ", "\u00a0"))  # MathML drops plain spaces at the ends
        if name == "operatorname":
            return ("mi", {"class": "fn"}, self.words())
        if name == "mathbb":
            words = self.words()
            if words not in DOUBLE:
                raise self.fail(f'\\mathbb{{{words}}} is not known.', f"Use one of {', '.join(sorted(DOUBLE))}.")
            return ("mi", {"mathvariant": "normal"}, DOUBLE[words])
        if name == "mathbf":
            words = self.words()
            if not re.fullmatch(r"[A-Za-z]+", words):
                raise self.fail("\\mathbf takes letters only.")
            return ("mi", {}, "".join(chr(0x1D400 + ord(w) - 65 if w < "a" else 0x1D41A + ord(w) - 97) for w in words))
        if name == "mathcal":
            words = self.words()
            if not re.fullmatch(r"[A-Z]", words):
                raise self.fail("\\mathcal takes one capital letter.")
            return ("mi", {"mathvariant": "normal"}, SCRIPT.get(words) or chr(0x1D49C + ord(words) - 65))
        if name in ("mathbin", "mathrel"):   # room on both sides, as around + or =
            gap = ("mspace", {"width": "0.2222em" if name == "mathbin" else "0.2778em"}, [])
            return ("mrow", {}, [gap, self.argument(), gap])
        if name == "bmod":
            return _mo("mod", lspace="0.2222em", rspace="0.2222em")
        if name == "pmod":
            return ("mrow", {}, [("mspace", {"width": "0.5em"}, []), _mo("(", stretchy="false"), ("mi", {"class": "fn"}, "mod"), ("mspace", {"width": "0.25em"}, []), self.argument(), _mo(")", stretchy="false")])
        if name in ACCENTS:
            inner = self.argument()
            wide = name in ("overline", "underline", "overrightarrow", "overleftrightarrow")
            if name == "overline":
                return ("mover", {"accent": "true", "class": "overline"}, [inner, _mo(ACCENTS[name], stretchy="true")])
            return ("munder" if name == "underline" else "mover", {"accent": "true"} if name != "underline" else {}, [inner, _mo(ACCENTS[name], stretchy="true" if wide else "false")])
        if name == "left":
            opened = self.fence()
            inner = self.row("\\right")
            self.take()
            closed = self.fence()
            return ("mrow", {}, [*([_mo(opened, stretchy="true")] if opened else []), *inner, *([_mo(closed, stretchy="true", form="postfix")] if closed else [])])
        if name in ("{", "}"):
            return _mo(name, stretchy="false")
        if "\\" + name in FENCES and name != "|":
            return _mo(FENCES["\\" + name], stretchy="false")
        if name == "|":
            return _mo("‖", stretchy="false")
        if name == "not":
            sign = self.take()
            if sign not in CROSSED:
                raise self.fail("\\not needs a sign after it that can be crossed out.", f"Use one of {', '.join(CROSSED)}.")
            return _mo(CROSSED[sign])
        if name == "begin":
            return self.table()
        if name == "right":
            raise self.fail("There is a \\right without a \\left.")
        if name == "\\":
            raise self.fail("A new line only works between \\begin and \\end.")
        raise self.fail(f"\\{name} is not known.", "The commands you can use are listed in the math guide.")

    def fence(self) -> str:
        t = self.take()
        if t not in FENCES:
            raise self.fail("\\left and \\right need a bracket after them.")
        return FENCES[t]

    def table(self) -> tuple:
        kind = self.words()
        if kind not in TABLES:
            raise self.fail(f"\\begin{{{kind}}} is not known.", f"Use one of {', '.join(TABLES)}.")
        rows: list = [[]]
        while True:
            rows[-1].append(("mtd", {}, self.row("&", "\\\\", "\\end")))
            t = self.take()
            if t == "\\\\":
                if self.peek() == "\\end":
                    self.take()
                    break
                rows.append([])
            elif t == "\\end":
                break
        if self.words() != kind:
            raise self.fail(f"\\begin{{{kind}}} and \\end don't match.")
        out = ("mtable", {"class": "math-cases" if kind == "cases" else "math-aligned", "displaystyle": "true"} if kind in ("cases", "aligned") else {},
               [("mtr", {}, r) for r in rows])
        opened, closed = TABLES[kind]
        if not opened:
            return out
        return ("mrow", {"class": f"math-{kind}"} if closed else {}, [_mo(opened, stretchy="true"), out, *([_mo(closed, stretchy="true", form="postfix")] if closed else [])])


def parse_tex(text: str) -> tuple:
    """The formula as nodes."""
    if not isinstance(text, str) or not text.strip(" \t\r\n"):
        raise MathSyntaxError("The formula is empty.")
    if len(text) > MAX_TEX:
        raise MathLimitError(f"A formula can have at most {MAX_TEX} characters.")
    return ("mrow", {}, _Tex(text).row(""))


def _write(node: tuple) -> str:
    tag, attrs, kids = node
    shown = "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in attrs.items())
    body = html.escape(kids, quote=False) if isinstance(kids, str) else "".join(_write(k) for k in kids)
    return f"<{tag}{shown}>{body}</{tag}>"


def to_mathml(text: str, display: bool = False) -> str:
    """The formula as a ``<math>`` element."""
    return f'<math{" display=" + chr(34) + "block" + chr(34) if display else ""}>{_write(parse_tex(text))}</math>'


# --- plain text ---------------------------------------------------------------

_UP = dict(zip("0123456789+−=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ"))
_DOWN = dict(zip("0123456789+−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎"))
_SPACED = set("=<>≤≥≠≈≡→⇒⇔↔⟹⟺∈∉⊂⊆∪∩∖∧∨×÷±∓+−⋅∣")


def _small(s: str, table: dict, mark: str) -> str:
    if s == "∘":
        return "°"
    if s and set(s) <= {"′"}:
        return s
    return "".join(table[c] for c in s) if s and all(c in table for c in s) else f"{mark}{s}" if len(s) == 1 else f"{mark}({s})"


def _tight(node: tuple) -> str:
    s = _plain(node)
    return s if re.fullmatch(r"[\w.√′]+|\((?:[^()]|\([^()]*\))*\)|.", s) else f"({s})"


def _plain(node: tuple) -> str:
    tag, attrs, kids = node
    if tag == "mtext":
        return kids.replace("\u00a0", " ")
    if tag in ("mi", "mn"):
        return kids
    if tag == "mo":
        return "" if kids == "\u2061" else kids
    if tag == "mspace":
        return " " if not attrs["width"].startswith("-") else ""
    if tag == "mfrac":
        return f"{_tight(kids[0])}/{_tight(kids[1])}" if "linethickness" not in attrs else f"{_plain(kids[0])} over {_plain(kids[1])}"
    if tag == "msqrt":
        return "√" + _tight(kids[0])
    if tag == "mroot":
        return _small(_plain(kids[1]), _UP, "^") + "√" + _tight(kids[0])
    if tag in ("msup", "msub", "msubsup", "munder", "mover", "munderover"):
        base = _plain(kids[0])
        if attrs.get("accent") or tag == "munder" and kids[1][0] == "mo":
            return base
        if tag in ("msup", "mover"):
            return base + _small(_plain(kids[1]), _UP, "^")
        low = _small(_plain(kids[1]), _DOWN, "_")
        return base + low + (_small(_plain(kids[2]), _UP, "^") if len(kids) == 3 else "")
    if tag == "mtable":
        return "; ".join(", ".join(filter(None, (_plain(("mrow", {}, d[2])) for d in r[2]))) if attrs.get("class") != "math-aligned"
                         else " ".join(filter(None, (_plain(("mrow", {}, d[2])) for d in r[2]))) for r in kids)
    out = ""
    for i, k in enumerate(kids):
        s = _plain(k)
        if k[0] == "mo" and s in ("=", "<", ">", "≤", "≥") and not i:
            out = f"{s} "
        elif k[0] == "mo" and s in _SPACED and i and k[1].get("form") != "prefix":
            out = out.rstrip(" ") + f" {s} "
        elif k[0] == "mo" and s in (",", ";"):
            out += s + " "
        elif k[0] == "mi" and k[1].get("class") == "fn" and out and out[-1].isalnum():
            out += " " + s
        else:
            out += s
    return re.sub(" +", " ", out)


def to_plain(text: str) -> str:
    """The formula in plain text: ``x² + 1/2``."""
    return _plain(parse_tex(text)).strip(" ")


#: ``$`...`$`` in a text, or a piece of inline code (which comes first where both could start).
INLINE_MATH = re.compile(r"\$`([^`\n]+)`\$|`[^`\n]+`")


def math_in(text: str) -> list[str]:
    """Every formula in a text."""
    return [m.group(1) for m in INLINE_MATH.finditer(text) if m.group(1) is not None]


def math_problem(text: str) -> str | None:
    """Why the math in a text can't be shown, or None. The same words in Python and JavaScript."""
    for tex in math_in(text):
        try:
            parse_tex(tex)
        except (MathSyntaxError, MathLimitError) as err:
            return f"has a formula that can't be shown: {err.message}"
    return None


def plain_text(text: str) -> str:
    """A text with its formulas in plain characters, for the terminal."""
    def swap(m: re.Match[str]) -> str:
        if m.group(1) is None:
            return m.group(0)
        try:
            return to_plain(m.group(1))
        except (MathSyntaxError, MathLimitError):
            return m.group(1)
    return INLINE_MATH.sub(swap, text)


__all__ = ["INLINE_MATH", "math_in", "math_problem", "parse_tex", "plain_text", "to_mathml", "to_plain"]
