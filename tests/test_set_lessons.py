"""The lessons about sets, functions and relations are right: every set, drawing, table and answer is worked out again.

Sets are read by ``texsets``, and relations are plain Python sets of pairs. Both do without the math tools of SparkQuill, so a mistake
in a tool can't hide a mistake in a lesson.
"""
import itertools
import math
import re
from fractions import Fraction
from urllib.parse import unquote

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run
from sparkquill.mathkit.graph import parse_graph

from .test_logic_lessons import tables
from .test_math_lessons import ANSWERS, DISCRETE_MATH, INLINE, ITEM
from .test_span_lessons import before_practice, formulas
from .texmath import is_near
from .texmath import value as number
from .texsets import always, value, worlds

UNIT = range(16, 32)
LESSONS = {int(p.name[:2]): p for p in DISCRETE_MATH if int(p.name[:2]) in UNIT}
GRAPH = re.compile(r"^```graph\n(.*?)^```", re.S | re.M)


def text_of(lesson: int) -> str:
    return before_practice(LESSONS[lesson])


def graphs(lesson: int) -> list[str]:
    return GRAPH.findall(LESSONS[lesson].read_text(encoding="utf-8"))


# --- relations with nothing but sets of pairs ------------------------------------

def reflexive(r, on):
    return all((a, a) in r for a in on)


def symmetric(r, on=()):
    return all((b, a) in r for a, b in r)


def antisymmetric(r, on=()):
    return all(a == b or (b, a) not in r for a, b in r)


def transitive(r, on=()):
    return after(r, r) <= set(r)


def after(second, first) -> set:
    """All pairs that you get by one step of ``first`` and then one of ``second``."""
    return {(a, d) for a, b in first for c, d in second if b == c}


def every_step(r) -> set:
    out = set(r)
    while not after(r, out) <= out:
        out |= after(r, out)
    return out


def made(rule, on) -> set:
    return {(a, b) for a in on for b in on if rule(a, b)}


def divides(a, b):
    return a != 0 and b % a == 0 or a == b == 0


def without_shortcuts(r) -> set:
    steps = {(a, b) for a, b in r if a != b}
    return steps - after(steps, steps)


def kind(r, on, goals) -> str:
    """Whether a set of pairs is a function, and which kind."""
    if any(sum(x == a for x, _ in r) != 1 for a in on):
        return "no function"
    ends = [b for _, b in r]
    return {(True, True): "both", (True, False): "injective", (False, True): "surjective", (False, False): "neither"}[len(set(ends)) == len(ends), set(ends) == set(goals)]


# --- the text ----------------------------------------------------------------------

#: What the capital letters stand for in a lesson, and what it calls false.
MEANT = {
    18: {"A": {1, 2, 3, 4}, "B": {3, 4, 5}, "U": set(range(1, 9))},
}
CALLED_FALSE = {r"\{1, 5\} \subseteq \{1, 2, 3\}"}


@pytest.mark.parametrize("lesson,many", {16: 1, 17: 3, 18: 1}.items())
def test_every_statement_about_listed_sets_is_right(lesson, many):
    env = {k: frozenset(v) for k, v in MEANT.get(lesson, {}).items()}
    count = 0
    for tex in formulas(text_of(lesson)):
        if not re.search(r"\\\{.*\\\}", tex) or not re.search(r"=|\\subseteq|\\in\b", tex) or re.search(r"\\mid|\\mathbb|\\dots|2 \\subseteq|^[A-Z] =", tex):
            continue
        assert value(tex, env) is (tex not in CALLED_FALSE), (lesson, tex)
        count += 1
    assert count >= many


def test_sets_with_a_rule():
    assert [x for x in range(99) if x * x < 20] == [0, 1, 2, 3, 4] and len([x for x in range(-99, 99) if x * x < 20]) == 9
    text = text_of(16)
    same = [value(s) for s in re.findall(r"^- \$`(.*)`\$$", text, flags=re.M)]
    assert len(same) == 3 and len(set(same)) == 1
    assert value(r"|\{\varnothing\}|") == 1


def test_the_table_of_all_subsets():
    head, *body = tables(LESSONS[17])[0]
    listed = [[value(s) for s in re.split(r"(?<=\}), (?=\\\{)", INLINE.findall(r[1])[0])] for r in body]
    assert [int(r[2]) for r in body] == [*map(len, listed)] == [math.comb(3, k) for k in range(4)]
    assert all(len(s) == int(r[0]) for r, row in zip(body, listed) for s in row)
    assert frozenset(itertools.chain(*listed)) == value(r"\mathcal{P}(\{1, 2, 3\})")
    assert value(r"\mathcal{P}(\mathcal{P}(\varnothing))") == value(r"\{\varnothing, \{\varnothing\}\}")


def region(line: str) -> tuple[str, int]:
    """The statement of a ``venn`` line, and how many circles it has."""
    said, _, many = line.removeprefix("venn ").partition(" of ")
    return said, int(many or (3 if "C" in said else 2))


#: What each drawing has to show, in the order of the lesson.
DRAWN = {
    18: [r"A \cap B", r"A \cup B", r"A \setminus B", r"\overline{A}", r"(A \cap B) \setminus C"],
    19: [r"\overline{A \cup B}", r"\overline{A} \cup \overline{B}", r"A \setminus (B \setminus C)", r"(A \setminus B) \setminus C"],
    20: [r"A \cup B", r"A \cap B \cap C"],
}


@pytest.mark.parametrize("lesson", DRAWN)
def test_every_drawing_fills_the_set_that_it_is_about(lesson):
    lines = [region(line) for g in graphs(lesson) for line in g.splitlines() if line.startswith("venn ")]
    assert len(lines) == len(DRAWN[lesson])
    for (said, many), tex in zip(lines, DRAWN[lesson]):
        assert many == (3 if "C" in tex else 2)
        for env in worlds():
            filled = {x for x in env["U"] if eval(said, {"__builtins__": {}}, {name: x in env[name] for name in "ABC"})}
            assert filled == value(tex, env), (said, tex)


#: The parts of the drawings: which of the circles hold the place.
PARTS = {
    2: {(-1.7, 0): "A", (0, 0): "AB", (1.7, 0): "B"},
    3: {(0, 0.2): "ABC", (0, 1.35): "AB", (-1, -0.25): "AC", (1, -0.25): "BC", (-1.6, 1.1): "A", (1.6, 1.1): "B", (0, -1.75): "C", (2.8, -2.5): ""},
}


def labels(graph: str, many: int) -> dict[str, list[int]]:
    found = re.findall(r'^text \((\S+), (\S+)\) "([\d ]+)"', graph, flags=re.M)
    return {PARTS[many][float(x), float(y)]: [*map(int, said.split())] for x, y, said in found}


def test_the_numbers_in_the_circles():
    a, b = MEANT[18]["A"], MEANT[18]["B"]
    assert labels(graphs(18)[0], 2) == {"A": sorted(a - b), "AB": sorted(a & b), "B": sorted(b - a)}
    assert labels(graphs(20)[0], 2) == {"A": [14 - 5], "AB": [5], "B": [11 - 5]}
    counts = {}
    for n in range(1, 61):
        part = "".join(name for name, d in zip("ABC", (2, 3, 5)) if n % d == 0)
        counts[part] = counts.get(part, 0) + 1
    assert labels(graphs(20)[1], 3) == {k: [v] for k, v in counts.items()}


def test_the_rules_for_sets():
    rules = [INLINE.findall(row[1])[0] for row in tables(LESSONS[19])[0][1:]]
    assert len(rules) == 5 and all(map(always, rules))
    blocks = re.findall(r"```math\n(.*?)\n```", text_of(19), flags=re.S)
    for left, right in re.findall(r"(\\overline\{A.*?) &= (.*?) \\(?:\\|end)", blocks[0]):
        assert always(f"{left} = {right}")
    steps = [s.strip() for s in re.sub(r"\\(begin|end)\{aligned\}|=\{\}|&", "", blocks[1]).split(r"\\")]
    assert len(steps) == 4 and always(" = ".join([r"(A \setminus B) \cup (A \cap B)", *steps]))
    assert not always(r"\overline{A \cup B} = \overline{A} \cup \overline{B}")
    left, right = r"A \setminus (B \setminus C)", r"(A \setminus B) \setminus C"
    env = {"A": frozenset({1}), "B": frozenset(), "C": frozenset({1})}
    assert value(left, env) == {1} and value(right, env) == set()
    env = {"A": frozenset({1, 2}), "B": frozenset({1}), "C": frozenset({2})}
    assert value(r"A \cup B = A \cup C", env) and not value("B = C", env)


def test_counting_without_counting_twice():
    def by(*ds):
        return lambda top: sum(any(n % d == 0 for d in ds) for n in range(1, top + 1))
    assert by(2, 5)(100) == 50 + 20 - 10 == 60 and by(3)(100) == 33 and by(2, 3, 5)(60) == 44 == 62 - 10 - 6 - 4 + 2
    rows = tables(LESSONS[20])[0][1:]
    assert [(int(d), int(n)) for r in rows for d, n in zip(r[0].split(","), r[1].split(","))] == [(d, 60 // d) for d in (2, 3, 5, 6, 10, 15, 30)]
    for env in worlds():
        a, b, c = (env[k] for k in "ABC")
        assert len(a | b | c) == len(a) + len(b) + len(c) - len(a & b) - len(a & c) - len(b & c) + len(a & b & c)


def test_products():
    head, *body = tables(LESSONS[21])[0]
    cells = {tuple(c.strip("()").split(", ")) for row in body for c in row[1:]}
    assert cells == {(row[0].strip("*"), top) for row in body for top in head[1:]} == set(itertools.product("sl", "tcw"))
    dots = {(int(a), int(b)) for a, b in re.findall(r"\((\d), (\d)\)", re.search(r"^scatter .*", graphs(21)[0], flags=re.M)[0])}
    assert dots == value(r"\{1, 2, 3\} \times \{1, 2\}")
    env = {"A": frozenset({1}), "B": frozenset({1}), "C": frozenset({2}), "D": frozenset({2})}
    assert len(value(r"(A \times B) \cup (C \times D)", env)) == 2 and len(value(r"(A \cup C) \times (B \cup D)", env)) == 4


# --- drawings with arrows ----------------------------------------------------------

def arrows(graph: str) -> set[tuple[str, str]]:
    """The arrows, lines and loops of a drawing, by the names of the dots that they join."""
    dots = [((float(x), float(y)), name) for x, y, name in re.findall(r'^point \((\S+), (\S+)\) "(\w+)"', graph, flags=re.M)]
    out = set()
    for x1, y1, x2, y2 in re.findall(r"^(?:vector|segment) \((\S+), (\S+)\) \((\S+), (\S+)\)", graph, flags=re.M):
        ends = [min((math.dist(p, dot), name) for dot, name in dots) for p in ((float(x1), float(y1)), (float(x2), float(y2)))]
        assert max(d for d, _ in ends) < 0.25
        out.add((ends[0][1], ends[1][1]))
    for x, y in re.findall(r"^curve \((\S+) \+ 0\.32cos\(t\), (\S+) \+", graph, flags=re.M):
        out.add((min((math.dist((float(x), float(y)), dot), name) for dot, name in dots)[1],) * 2)
    return out


def named(pairs) -> set[tuple[str, str]]:
    return {(str(a), str(b)) for a, b in pairs}


FLIGHTS = {("a", "b"), ("b", "c"), ("c", "d"), ("d", "b")}


@pytest.mark.parametrize("lesson,place,right", [
    (22, 0, {(1, "r"), (2, "b"), (3, "r")}), (22, 1, {(1, "r"), (3, "g"), (3, "b")}),
    (23, 0, {(1, "b"), (2, "a")}), (23, 1, {(1, "a"), (2, "b"), (3, "a")}), (23, 2, {(1, "b"), (2, "c"), (3, "a")}),
    (25, 0, made(divides, range(1, 5))), (25, 1, {(1, 2), (2, 1), (2, 3)}),
    (26, 0, {(1, 4), (4, 7), (1, 7), (2, 5), (3, 6)}),
    (27, 0, without_shortcuts(made(divides, (1, 2, 3, 4, 6, 12)))), (27, 1, {("s", "h"), ("t", "h"), ("r", "j")}),
    (28, 0, FLIGHTS),
])
def test_every_arrow_is_where_it_should_be(lesson, place, right):
    graph = graphs(lesson)[place]
    assert arrows(graph) == named(right)
    alt = re.search(r"^alt: (.*)", graph)[1]
    said = re.findall(r"from (\w) to (\w)", alt)
    assert not said or named(right) - {(a, a) for a, _ in named(right)} == set(said)


def test_the_kinds_of_functions():
    for place, on, goals, right in ((0, "12", "abc", "injective"), (1, "123", "ab", "surjective"), (2, "123", "abc", "both")):
        assert kind(arrows(graphs(23)[place]), on, goals) == right
    assert kind(arrows(graphs(22)[0]), "123", "rgb") == "neither" and kind(arrows(graphs(22)[1]), "123", "rgb") == "no function"
    for m, n in itertools.product(range(1, 5), repeat=2):
        kinds = [kind({*enumerate(goals)}, range(m), range(n)) for goals in itertools.product(range(n), repeat=m)]
        assert len(kinds) == n ** m
        assert (("injective" in kinds or "both" in kinds) == (m <= n)) and (("surjective" in kinds or "both" in kinds) == (m >= n)) and (("both" in kinds) == (m == n))
        assert m != n or set(kinds) <= {"both", "neither"}
    assert [math.floor(3.7), math.ceil(3.7), math.floor(-1.5), math.ceil(50 / 8)] == [3, 4, -2, 7]


def test_one_function_after_the_other():
    f, g = {(1, "a"), (2, "c"), (3, "b")}, {("a", "x"), ("b", "x"), ("c", "y")}
    body = tables(LESSONS[24])[0][1:]
    assert {(int(r[0]), r[1]) for r in body} == f and {(r[1], r[2]) for r in body} == g
    assert {(int(a), b) for a, b in (r[3].strip("()").split(", ") for r in body)} == after(g, f)
    code = {(x, (x + 3) % 26) for x in range(26)}
    assert kind(code, range(26), range(26)) == "both" and (24, 1) in code and all((y - 3) % 26 == x for x, y in code)


def test_the_table_of_relations():
    rules = {
        "a = b": lambda a, b: a == b, r"a \le b": lambda a, b: a <= b, "a < b": lambda a, b: a < b, "a": divides, r"a \ne b": lambda a, b: a != b,
        "same birthday": lambda a, b: a % 3 == b % 3, "is a friend": lambda a, b: abs(a - b) == 1,
    }
    body = tables(LESSONS[25])[0][1:]
    assert len(body) == len(rules)
    for row in body:
        found = INLINE.findall(row[0])
        rule = rules[found[0] if found else next(k for k in rules if len(k) > 9 and k in row[0])]
        r = made(rule, range(7))
        assert [c == "yes" for c in row[1:]] == [test(r, range(7)) for test in (reflexive, symmetric, antisymmetric, transitive)], row
    small = [set(c) for n in range(5) for c in itertools.combinations(itertools.product(range(2), repeat=2), n)]
    assert len(small) == 2 ** 4 and 2 ** 16 == 65536 and len(made(divides, range(1, 5))) == 8


def test_classes_of_rests():
    text = text_of(26)
    for rest, listed in re.findall(r"^- \$`\[(\d)\] = \\\{\\dots, (.*?), \\dots\\\}`\$", text, flags=re.M):
        shown = [*map(int, listed.split(","))]
        assert shown == [n for n in range(shown[0], shown[-1] + 1) if n % 3 == int(rest)]
    r = made(lambda a, b: a % 3 == b % 3, range(1, 8))
    assert reflexive(r, range(1, 8)) and symmetric(r) and transitive(r)
    assert Fraction(1, 2) == Fraction(2, 4) == Fraction(3, 6) and 3 % 12 == 15 % 12 == 27 % 12 and 100 % 7 == 2


def orders(items, before) -> list[tuple]:
    return [p for p in itertools.permutations(items) if all(p.index(a) < p.index(b) for a, b in before)]


def test_orders():
    on = (1, 2, 3, 4, 6, 12)
    r = made(divides, on)
    assert len(r) == 18 and reflexive(r, on) and antisymmetric(r) and transitive(r) and len(without_shortcuts(r)) == 7
    assert every_step(without_shortcuts(r)) | {(a, a) for a in on} == r
    clothes = orders("sthrj", {("s", "h"), ("t", "h"), ("r", "j")})
    shown = [tuple(t.split(", ")) for t in INLINE.findall(text_of(27)) if re.fullmatch(r"\w(, \w){4}", t)]
    assert len(shown) == 2 and set(shown) <= set(clothes)
    assert not orders("abc", {("a", "b"), ("b", "c"), ("c", "a")})


def test_steps_and_shortcuts():
    body = tables(LESSONS[28])[0][1:]
    pairs = [[tuple(c.strip("()").split(", ")) for c in row] for row in body]
    assert {p[0] for p in pairs} == FLIGHTS and all(p[0][1] == p[1][0] and p[2] == (p[0][0], p[1][1]) for p in pairs)
    two = after(FLIGHTS, FLIGHTS)
    assert {p[2] for p in pairs} == two and len(FLIGHTS | two) == 8
    whole = every_step(FLIGHTS)
    assert whole - FLIGHTS - two == {("a", "d"), ("b", "b"), ("c", "c"), ("d", "d")} and len(whole) == 12 and not any(b == "a" for _, b in whole)
    grid = [*itertools.product(range(3), repeat=2)]
    for filled in range(512):  # every relation on three members
        r = {p for k, p in enumerate(grid) if filled >> k & 1}
        two = after(r, r)
        assert every_step(r) == r | two | after(r, two) and transitive(every_step(r))


def zigzag(n: int) -> int:
    return (n + 1) // 2 if n % 2 else -n // 2


def test_endless_lists():
    head, body = tables(LESSONS[29])[0]
    assert [int(c.replace("−", "-")) for c in body[1:]] == [zigzag(int(n)) for n in head[1:]]
    assert sorted(map(zigzag, range(2001))) == [*range(-1000, 1001)]
    graph = graphs(29)[0]
    dots = [(int(a), int(b)) for a, b in re.findall(r"\((\d), (\d)\)", re.search(r"^scatter .*", graph, flags=re.M)[0])]
    assert dots == [(s - k, k) for s in range(4) for k in range(s + 1)]
    path = [((int(a), int(b)), (int(c), int(d))) for a, b, c, d in re.findall(r"^segment \((\d), (\d)\) \((\d), (\d)\)", graph, flags=re.M)]
    assert path[0][0] == (0, 0) and all(one[1] == two[0] for one, two in itertools.pairwise(path))


def changed(rows: list[str]) -> list[int]:
    """Cantor's new number: 5 where the diagonal has a 4, and 4 everywhere else."""
    return [5 if row[k] == "4" else 4 for k, row in enumerate(rows)]


def test_the_diagonal():
    first, *_, second = tables(LESSONS[30])
    cells = [r[1].removeprefix("0.").rstrip("…") for r in first[1:]]
    assert [c.index("*") for c in cells] == [*range(5)]  # the bold digits are the diagonal
    assert [c.split("**")[1] for c in cells] == list("53107") and changed([c.replace("*", "") for c in cells]) == [4] * 5
    f = {int(INLINE.findall(r[0])[0] if "$" in r[0] else r[0]): value(INLINE.findall(r[1])[0]) for r in second[1:]}
    assert [r[2] == "yes" for r in second[1:]] == [a in f[a] for a in f]
    assert len(f) == 3 and left_out(f) == {2, 3} and left_out(f) not in f.values()
    subsets = value(r"\mathcal{P}(\{1, 2, 3\})")
    assert all(left_out(dict(zip((1, 2, 3), fs))) not in fs for fs in itertools.product(subsets, repeat=3))


def left_out(f: dict) -> set:
    return {a for a in f if a not in f[a]}


# --- the practice problems ----------------------------------------------------------

E1 = {"A": frozenset({1, 3, 5, 7}), "B": frozenset({3, 4, 5, 6}), "U": frozenset(range(1, 9))}
F, G = (lambda x: 3 * x), (lambda x: x - 4)
STEPS, PAIR = {(1, 2), (2, 3), (3, 4)}, {(1, 2), (2, 1)}
BY = made(divides, (2, 3, 5, 6, 10, 30))


def words(r) -> str:
    """The properties of a relation on 1, 2 and 3, as the answers name them."""
    has = [name for name, test in (("reflexive", reflexive), ("symmetric", symmetric), ("antisymmetric", antisymmetric), ("transitive", transitive)) if test(r, (1, 2, 3))]
    said = ", ".join(has[:-1]) + " and " + has[-1] if len(has) > 1 else f"{has[0]} only"
    return said[0].upper() + said[1:] + "."


def either(*tests) -> int:
    return sum(any(t(n) for t in tests) for n in range(1, 101))


#: For each lesson: a set, a number or a formula that the answer has to start with, or the start of the answer in words.
PRACTICE = {
    16: [{x for x in range(99) if x < 4}, {x for x in range(-99, 99) if x * x == 9}, {x for x in range(1, 99) if 12 % x == 0}, {x for x in range(99) if 2 * x + 1 == 6}, len({4, 4, 7, 7, 7}), len(range(-3, 4)), 2, 6 % 4 == 0, {1, 2, 3} == {3, 1, 2}],
    17: [{2, 4} <= {1, 2, 3, 4}, frozenset({1}) in {1, 2}, True, True, 2 ** 5, 2 ** 6 - 1, int(math.log2(128)), value(r"\mathcal{P}(\{4, 9\})"), "Yes, because $`4k + 2 = 2(2k + 1)`$. But not"],
    18: [*(value(t, E1) for t in (r"A \cap B", r"A \cup B", r"A \setminus B", r"B \setminus A", r"\overline{B}", r"A \triangle B", r"\overline{A} \cap \overline{B}")), r"$`\varnothing`$ and $`A`$", r"$`A \subseteq B`$"],
    19: [r"A \cap A", r"A \cup \overline{A}", r"A \cap (A \cup B)", r"\overline{\overline{A} \cap B}", r"(A \cup B) \setminus B", "No", "Yes", "Yes", "No"],
    20: [12 + 9 - 4, 20 + 15 - 28, 30 - (18 + 12 - 7), either(lambda n: n % 3 == 0, lambda n: n % 4 == 0), 6 + 8, 25 + 18 + 12 - 10 - 6 - 5 + 3, 25 - 10 - 6 + 3, 7 + 5],
    21: ["No for the pairs, and yes", "$`x = 3`$ and $`y = 3`$", set(itertools.product((0, 1), (5, 6))), 42, 8, 64, 26 ** 2 * 10 ** 3, "At least one of them is empty", len([1 for a in range(4) for b in range(4) if a < b])],
    22: ["Yes", "No", "No", {x * x for x in range(-2, 3)}, r"$`\{0, 1, 2, \dots, 9\}`$", math.floor(-0.2), 5 ** 2, 2 ** 5, math.ceil(200 / 45)],
    23: ["Both", "Neither", "Both", "Injective, but not surjective", "Surjective, but not injective", "Both", "No", "Yes", "Injective"],
    24: [G(F(5)), F(G(5)), lambda x: F(G(x)), lambda x: (x + 2) / 5, {("b", 1), ("c", 2), ("a", 3)}, "No", "".join(chr((ord(c) - 65 + 3) % 26 + 65) for c in "DOG"), "Nothing", "Yes"],
    25: [words({(1, 1), (2, 2), (3, 3), (1, 2)}), words(PAIR), words({(1, 2), (2, 3), (1, 3)}), words(set()), "Yes", "No", "No", len(made(lambda a, b: a <= b, range(5))), 2 ** 9],
    26: ["Yes", "No. It isn't symmetric", "No. It isn't transitive", "Yes", "Yes" if (17 - 5) % 4 == 0 else "No", "Yes" if (23 - 9) % 5 == 0 else "No", f"$`{', '.join(str(n) for n in range(1, 21) if n % 6 == 3)}`$", 10, (9 + 50) % 12],
    27: ["Both", "No", "A partial order, but not a total one", f"$`{', '.join(str(b) for b in (2, 3, 5, 6, 10, 30) if sum(y == b for _, y in BY) == 1)}`$", "Yes, 30", len(without_shortcuts(BY)), len(orders("abcd", {("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")})), 8, "No"],
    28: [after(STEPS, STEPS), after(STEPS, after(STEPS, STEPS)), len(every_step(STEPS)), every_step(PAIR), "$`(1, 1), (2, 2), (3, 3)`$", '"is an ancestor of"', "$`a < b`$", "$`T`$ itself", 6],
    29: [lambda n: n + 5, lambda n: 2 * n + 1, lambda n: 7 * n, lambda n: n + 10, lambda n: n * n, zigzag(20), next(n for n in range(999) if zigzag(n) == 50), "Yes", "Yes"],
    30: [f"$`{', '.join(map(str, changed(['2718', '1414', '5772', '6931'])))}`$", "The third digits are different", "Countable", "Uncountable", "Uncountable", "Uncountable", left_out({1: {2}, 2: {1, 2}, 3: {1, 2, 3}}), left_out({a: {a} for a in range(9)}), "No"],
    31: ["Possible", "Possible", "Impossible", "Possible", "Yes", "No", "Yes", False, "No"],
}


@pytest.mark.parametrize("lesson", UNIT)
def test_every_practice_answer_is_right(lesson):
    _, body = parse_front_matter(LESSONS[lesson].read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(GRAPH.sub("", body)).groups())
    assert [*problems] == [*answers] == [str(k + 1) for k in range(len(PRACTICE[lesson]))]
    for right, answer in zip(PRACTICE[lesson], answers.values()):
        first = (INLINE.findall(answer) or [""])[0]
        if isinstance(right, bool):
            assert re.match(r"True\b" if right else r"False\b", answer), answer
        elif isinstance(right, str) and lesson == 19 and "\\" in right:  # a shorter way to write the same set
            assert answer.startswith("$`") and always(f"{right} = {first}") and len(first) < len(right), answer
        elif isinstance(right, str):
            assert answer.startswith(right), (right, answer)
        elif isinstance(right, (set, frozenset)):
            assert answer.startswith("$`") and value(first.replace("-", " -")) == right, (right, answer)
        elif callable(right):
            letter = "n" if "n" in first else "x"
            assert answer.startswith("$`") and all(is_near(number(first, {letter: x}), right(x)) for x in range(1, 7)), answer
        else:
            assert answer.startswith("$`") and number(first) == right, (right, answer)


def test_the_rest_of_the_answers():
    for tex, right in ((r"A \setminus B = B \setminus A", False), (r"(A \cup B) \setminus C = (A \setminus C) \cup (B \setminus C)", True), (r"A \cup (B \setminus A) = B", False)):
        assert always(tex) is right
    assert all(env["U"] - env["B"] <= env["U"] - env["A"] for env in worlds() if env["A"] <= env["B"])
    assert {4 * k + 2 for k in range(50)} <= {2 * k for k in range(200)} and 4 % 4 != 2
    assert [kind({*zip((1, 2, 3), goals)}, (1, 2, 3), "abc") for goals in ("acb", "aab")] == ["both", "neither"]
    # a way that goes around six places and ends where it started needs six steps, and no way needs more
    ring = {(k, (k + 1) % 6) for k in range(6)}
    reached, steps = set(), []
    now = ring
    while not now <= reached:
        reached |= now
        steps.append(len(reached))
        now = after(ring, now)
    assert len(steps) == 6 and steps[-1] == 36


def test_every_line_for_the_math_tools_works():
    """The link opens the line that is shown, and the tool finds what the lesson says."""
    found = {}
    for lesson, path in LESSONS.items():
        for shown, link in re.findall(r"`([^`\n]+)` \(\[try it\]\(/math#([^)]+)\)\)", path.read_text(encoding="utf-8")):
            assert unquote(link) == shown
            found.setdefault(lesson, []).append(run(shown).text)

    def as_set(text):
        return value(text.replace("{", "\\{").replace("}", "\\}"))
    assert found.pop(17)[0].count("{") == 9
    assert as_set(found[25].pop()) == made(divides, range(1, 5))
    assert as_set(found.pop(26)[0]) == {frozenset({1, 4, 7}), frozenset({2, 5}), frozenset({3, 6})}
    hasse, line = found.pop(27)
    assert as_set(hasse) == without_shortcuts(made(divides, (1, 2, 3, 4, 6, 12)))
    assert tuple(line.strip("[]").split(", ")) in orders("sthrj", {("s", "h"), ("t", "h"), ("r", "j")})
    assert as_set(found.pop(28)[0]) == every_step(FLIGHTS)
    assert as_set(found.pop(29)[0]) == set(itertools.product(range(3), repeat=2))
    assert as_set(found.pop(21)[0]) == set(itertools.product("sl", "tcw"))
    assert found == {
        16: ["{2, 3, 5}", "3", "true"],
        18: ["{1, 2, 5}", "{1, 2, 3, 4, 5}"],
        19: ["true", "true"],
        20: ["{2, 3, 4, 6, 8, 9, 10, 12}"],
        22: ["neither injective nor surjective"],
        23: ["surjective"],
        24: ["{(1, x), (2, y), (3, x)}", "{(a, 1), (b, 3), (c, 2)}"],
        25: ["none of them"],
        31: ["no solution"],
    }


def test_the_graphs_can_be_drawn():
    assert {n: len(graphs(n)) for n in UNIT if graphs(n)} == {18: 5, 19: 4, 20: 2, 21: 1, 22: 2, 23: 3, 25: 2, 26: 1, 27: 2, 28: 1, 29: 1}
    for g in itertools.chain(*map(graphs, UNIT)):
        parse_graph(g)


def test_the_checks_can_fail():
    assert not always(r"A \cup B = A") and always(r"A \cup (A \cap B) = A")
    assert not transitive({(1, 2), (2, 3)}) and transitive({(1, 2), (2, 3), (1, 3)}) and not antisymmetric(PAIR)
    assert kind({(1, "a")}, (1, 2), "a") == "no function"
