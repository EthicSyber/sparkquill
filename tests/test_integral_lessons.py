r"""The lessons about integrals are right: every formula, table and answer is worked out again.

An integral with limits is added up with plain numbers. For one without, both sides of ``\int f(x) \, dx = F(x) + C`` are turned into slopes:
the left side is f, and the slope of the right side is measured with two values close to each other.
"""
import itertools
import math
import re

import pytest

from sparkquill.errors import MathError
from sparkquill.mathkit import run
from sparkquill.mathkit.calculus import quad

from .test_curve_lessons import rounded, table_of
from .test_derivative_lessons import check_practice as check_one
from .test_derivative_lessons import near_slope, number_of, practice, text_of, typed
from .test_math_lessons import BLOCK, CALCULUS, INLINE
from .test_matrix_lessons import split
from .texmath import is_near, letters, value

UNIT = range(30, 44)
LESSONS = [p for p in CALCULUS if number_of(p) in UNIT]
PLACES = (0.31, 0.62, 0.87)

ONE = r"(?:\{((?:[^{}]|\{[^{}]*\})*)\}|(\\pi|[\w]))"
INTEGRAL = re.compile(rf"\\int(?:_{ONE}\^{ONE})?(?![a-z])(.*?)(?:\\, |\s)?d([a-z])(?![a-z])")
BRACKET = re.compile(rf"\\left\[(.*?)\\right\]_{ONE}\^{ONE}")
SUM = re.compile(r"\\sum_\{k=1\}\^\{n\}(.*)$")
NAMED = re.compile(r"^\s*([fFAThvra])('*)\(([a-z])\)\s*$")
WORDS = re.compile(r"\\(le|ge|ne|text|lim|to|Rightarrow)(?![a-z])|[<>]|A\(x \+ h\)")

ROOT = {"f": lambda x: math.sqrt(3) * x + 1, "g": lambda x: math.cos(x) + 2, "F": lambda x: math.sqrt(3) * x * x / 2 + x}  # any functions will do for a rule
#: Rules about all functions, tried out with ``ROOT``, and equations that hold for the numbers of an example.
RULES = {
    35: {r"\int_a^c f(x) \, dx = \int_a^b f(x) \, dx + \int_b^c f(x) \, dx", r"\int_b^a f(x) \, dx = -\int_a^b f(x) \, dx", r"\int_a^a f(x) \, dx = 0",
         r"\int_a^b \left(3f(x) + g(x)\right) dx = 3\int_a^b f(x) \, dx + \int_a^b g(x) \, dx"},
    36: {r"\frac{d}{dx} \int_a^x f(t) \, dt = f(x)"}, 37: {r"\int_a^b f(x) \, dx = F(b) - F(a)"},
    43: {r"\frac{d}{dx} \int_a^x f(t) \, dt = f(x)", r"\int_a^b f(x) \, dx = F(b) - F(a)"},
}
#: What an equation says about one moment, a definition or a question. The numbers in them are checked by ``run`` below.
SAYS = {
    30: {"F'(x) = f(x)"}, 31: {"n = -1"}, 32: {"F(0) = 3", "v(0) = 20", "h(0) = 25", "1^2 + C = 5", "C = 4", "F'(x) = e^x", "e^0 + C = 3", "C = 2", "h(t) = 0", "-5(t - 5)(t + 1) = 0"},
    33: {"y = x^2"}, 34: {"y = 2 - x", r"y = \sqrt{4 - x^2}", "x^2 + y^2 = 4"},
    35: {r"\int_{-a}^{a} f(x) \, dx = 2\int_0^a f(x) \, dx", r"\int_{-a}^{a} f(x) \, dx = 0"}, 36: {r"A(x) = \int_a^x f(t) \, dt"},
    37: {r"A(x) = \int_a^x f(t) \, dt", "F(x) = A(x) + C", r"F(b) - F(a) = \left(A(b) + C\right) - \left(A(a) + C\right) = A(b) - 0", "A(a) = 0"},
    38: {r"\frac{du}{dx} = 2x"}, 39: {"x = u - 1"},
    40: {"y = x + 2", "y = x^2", "x^2 = x + 2", "(x - 2)(x + 1) = 0", "y = x^3", "y = x", "y = 0", "x = y^2", "x = y + 2"},
    41: {"y = x^2", r"x = \sqrt{3}", "x^2 = 3", r"f(c) \cdot (b - a) = \int_a^b f(x) \, dx", "t = 0", "t = 12"},
    42: {r"\int_a^b F'(t) \, dt = F(b) - F(a)"}, 43: set(),
}
#: How each practice problem is solved. "int" is an integral in the problem itself, "d" the slope of one, and the rest is as in test_derivative_lessons.py.
LINES = {
    "30.1": "same: fromslope(2x, 0, 7)", "30.2": "word: diff(x^3 + 4) -> 3x^2 -> Yes.", "30.3": "int", "30.4": "int", "30.5": "int", "30.6": "same: diff(ln(x^2 + 1))", "30.7": "word: diff(x*ln(x) - x) -> ln(x) -> Yes.", "30.8": "8 - 3",
    "31.1": "int", "31.2": "int", "31.3": "int", "31.4": "int", "31.5": "int", "31.6": "int", "31.7": "int", "31.8": "int", "31.9": "int",
    "32.1": "same: fromslope(4x, 0, 3)", "32.2": "same: fromslope(3x^2 - 2, 2, 5)", "32.3": "same: fromslope(cos(x), 0, 1)", "32.4": "same: fromslope(e^x, 0, 5)", "32.5": "same: fromslope(1/x, 1, 2)", "32.6": "sqrt(45/5)",
    "32.7": "integrate(20 - 4t, 0, 5)", "32.8": "same: fromslope(fromslope(6x, 0, 2), 0, 1)",
    "33.1": "rectangles(x, 0, 4, 4, right)", "33.2": "rectangles(x, 0, 4, 4, left)", "33.3": "integrate(x, 0, 4)", "33.4": "rectangles(x^2, 0, 2, 4, right)", "33.5": "(10 - 2)/40", "33.6": "word: rectangles(x, 0, 5, 5, right) - 25/2 > 0 -> true -> Too much.",
    "33.7": "(10 - 2)*0.01", "33.8": "limit(4(n + 1)/n, n, inf)",
    "34.1": "int", "34.2": "int", "34.3": "int", "34.4": "int", "34.5": "int", "34.6": "areabetween(x - 4, 0, 0, 6)", "34.7": "int", "34.8": "7 - 10",
    "35.1": "5 - 3", "35.2": "-5", "35.3": "2*5 - 4", "35.4": "integrate(x^2, 6, 6)", "35.5": "int", "35.6": "int", "35.7": "2*7", "35.8": "ends: 2*3, 6*3",
    "36.1": "d", "36.2": "d", "36.3": "d", "36.4": "d", "36.5": "d", "36.6": "d", "36.7": "word: integrate(-1, 0, 2) -> -2 -> It falls.", "36.8": "word: extremes(integrate(3 - x, x)) -> [3] -> A hill",
    "37.1": "int", "37.2": "int", "37.3": "int", "37.4": "int", "37.5": "int", "37.6": "int", "37.7": "int", "37.8": "int", "37.9": r"word: domain(1/x) -> x != 0 -> $`\dfrac{1}{x}`$ has no value at 0",
    "38.1": "int", "38.2": "int", "38.3": "int", "38.4": "int", "38.5": "int", "38.6": "int", "38.7": "int", "38.8": "int", "38.9": "int",
    "39.1": "ends: 0^2 + 1, 1^2 + 1", "39.2": "integrate(2x*(x^2 + 1)^3, 0, 1)", "39.3": "int", "39.4": "int", "39.5": "int", "39.6": "int", "39.7": "int", "39.8": "int",
    "40.1": "areabetween(4x, x^2)", "40.2": "areabetween(4 - x^2, 0)", "40.3": "areabetween(sqrt(x), x)", "40.4": "areabetween(x^2, 8 - x^2)", "40.5": "areabetween(x^3 - 4x, 0)", "40.6": "areabetween(e^x, 1, 0, 1)", "40.7": "areabetween(sin(x), cos(x), 0, pi/4)",
    "40.8": "areabetween(y^2, 4)",
    "41.1": "avgvalue(2x, 0, 5)", "41.2": "avgvalue(3x^2, 0, 2)", "41.3": "avgvalue(sin(x), 0, pi)", "41.4": "avgvalue(1/x, 1, e)", "41.5": "avgvalue(sqrt(x), 0, 9)", "41.6": "avgvalue(x^3, -2, 2)", "41.7": "same: 2/sqrt(3)", "41.8": "65*4",
    "42.1": "integrate(6t, 0, 5)", "42.2": "integrate(4 - 2t, 0, 5)", "42.3": "integrate(abs(4 - 2t), 0, 5)", "42.4": "integrate(12/(t + 1), 0, 3)", "42.5": "50 + integrate(3t^2, 0, 2)", "42.6": "integrate(20 - 0.1x, 0, 100)", "42.7": "integrate(200e^t, 0, 2)",
    "42.8": "ends: integrate(cos(t), 0, pi), integrate(abs(cos(t)), 0, pi)",
    "43.1": "int", "43.2": "int", "43.3": "int", "43.4": "int", "43.5": "same: fromslope(6x^2, 1, 7)", "43.6": "same: diffint(ln(t^2 + 1), t, 2, x)", "43.7": "areabetween(x^2, 2x)", "43.8": "avgvalue(e^x, 0, 2)",
    "43.9": "ends: integrate(3t^2 - 12, 0, 3), integrate(abs(3t^2 - 12), 0, 3)", "43.10": "int",
}


# --- integrals in LaTeX ---------------------------------------------------------

def add_up(body: str, letter: str, low: float, high: float, world: dict) -> float:
    body = body.strip() or "1"
    return quad(lambda env: value(body, {**world, letter: env[letter]}), letter, low, high)


def named(tex: str, known: dict, world: dict) -> str:
    """``f(2)`` or ``F(b)`` as a number, for the functions that a lesson has named."""
    def number(m) -> str:
        run_it = known.get((m[1], len(m[2])))
        return f"({run_it(value(m[3], world)):.15f})" if run_it else m[0]
    return re.sub(r"(?<![a-zA-Z\\])([fFAThvrag])('*)\(([^()]+)\)", number, tex)


def size(tex: str, world: dict, known: dict) -> float:
    """The value of one side: integrals with limits, square brackets and sums are worked out first."""
    if tex.strip().startswith(r"\frac{d}{dx} \int"):
        rest = tex.strip().removeprefix(r"\frac{d}{dx}")
        return near_slope(lambda x: size(rest, {**world, "x": x}, known), world["x"])
    if m := SUM.search(tex):
        total = 0.0
        for k in range(1, int(world["n"]) + 1):
            total += value(m[1], {**world, "k": k})
        return size(f"{tex[:m.start()]} ({total:.15f})", world, known)
    if m := INTEGRAL.search(tex):
        assert m[1] or m[2], f"an integral without limits has no value: {tex}"
        low, high = (value(a or b, world) for a, b in ((m[1], m[2]), (m[3], m[4])))
        body = m[5].strip()

        def height(env) -> float:
            inner = {**world, m[6]: env[m[6]]}
            return value(named(body, known, inner) or "1", inner)
        return size(f"{tex[:m.start()]} ({quad(height, m[6], low, high):.12f}) {tex[m.end():]}", world, known)
    if m := BRACKET.search(tex):
        letter = min(letters(m[1]) - {"e"})
        low, high = (value(a or b, world) for a, b in ((m[2], m[3]), (m[4], m[5])))
        gap = value(m[1], {letter: high}) - value(m[1], {letter: low})
        return size(f"{tex[:m.start()]} ({gap:.12f}) {tex[m.end():]}", world, known)
    return value(named(tex, known, world), world)


def slope_of(tex: str, x: float, letter: str, inside: dict) -> float:
    """The slope of a family of functions, written with an integral sign or with ``+ C``, at one place."""
    def at(v: float) -> dict:
        return {letter: v, **{u: f(v) for u, f in inside.items() if u != letter}}
    total = 0.0
    for m in INTEGRAL.finditer(tex):
        before = tex[:m.start()].strip()
        front = value(before, {}) if before and before != "-" else -1 if before else 1
        across = 1 if m[6] == letter else near_slope(inside[m[6]], x)
        total += front * value(m[5].strip() or "1", at(x)) * across
    if INTEGRAL.search(tex):
        return total
    assert re.search(r"\+ C$", tex.strip()), tex
    return near_slope(lambda v: value(re.sub(r"\+ C$", "", tex.strip()), at(v)), x)


def check_equation(tex: str, lesson: int, known: dict) -> bool:
    """Checks one equation, and says whether there was something to check."""
    tex = tex.strip().rstrip(",")
    if tex in RULES.get(lesson, ()):
        world, rules = {"a": 0.3, "b": 1.7, "c": 2.4, "x": 1.1}, {(k, 0): f for k, f in ROOT.items()}
        sizes = [size(p, world, rules) for p in tex.split("=")]
        assert all(is_near(a, b, 1e-6) for a, b in itertools.pairwise(sizes)), f"CA{lesson}: {tex}"
        return True
    if tex in SAYS[lesson] or WORDS.search(tex):
        return False
    signs = re.findall(r"(?<!k)=|\\approx", tex)
    parts = [p.strip() for p in re.split(r"(?<!k)=|\\approx", tex)]
    if m := NAMED.match(parts[0]):
        name, order, letter = m[1], len(m[2]), m[3]
        if letter in "xt":
            free = "+ C" in tex or "C_" in tex  # the whole family
            runs = [lambda x, p=re.sub(r"\+ C(_\d)?", "", p): value(p, {letter: x}) for p in parts[1:]]
            assert all(is_near(r(x), runs[0](x)) for r in runs for x in PLACES), f"CA{lesson}: {tex}"
            for up in (order - 1, order + 1):  # the function before it, or the slope that came first
                if (name, up) in known:
                    pair = (runs[-1], known[name, up]) if up < order else (known[name, up], runs[-1])
                    assert all(is_near(pair[0](x), near_slope(pair[1], x), 1e-5) for x in PLACES), f"CA{lesson}: {tex}"
            known[name, order] = runs[-1]
            return free or bool(order) or len(runs) > 1
    if re.fullmatch(r"[uy]", parts[0]) and lesson in (38, 39):
        known["u"] = lambda x, p=parts[1]: value(p, {"x": x})
        return False
    if re.fullmatch(r"d[ux]|x \\, dx", parts[0]):  # du = 2x \, dx
        if parts[0] == "du":
            front = re.sub(r"\\,|dx", "", parts[1]).strip()
            assert all(is_near(-1 if front == "-" else value(front or "1", {"x": x}), near_slope(known["u"], x)) for x in PLACES), f"CA{lesson}: {tex}"
        else:  # x \, dx = \frac{1}{2} \, du
            assert parts[1].endswith("du") and all(is_near(x, value(parts[1].removesuffix(r"\, du"), {}) * near_slope(known["u"], x)) for x in PLACES), f"CA{lesson}: {tex}"
        return True
    if "C" in letters(re.sub(r"\\int.*?d[a-z]", "", tex)) or r"\int" in tex and not re.search(r"\\int_", tex):
        letter = INTEGRAL.search(parts[0])[6]
        inside = {"u": known["u"]} if "u" in known else {}
        for x in PLACES:
            if "n" in letters(tex):
                sizes = [slope_of(re.sub(r"(?<![a-z\\])n(?![a-z])", "3", p), x, letter, inside) for p in parts]
            else:
                sizes = [slope_of(p, x, letter, inside) for p in parts]
            assert all(is_near(a, b, 1e-5) for a, b in itertools.pairwise(sizes)), f"CA{lesson}: {tex} {sizes}"
        return True
    world = {"x": 0.8, "n": 7}
    if parts[0] == r"\text{average}":
        return False
    sizes = [size(p, world, known) for p in parts]
    for (a, b), sign, last in zip(itertools.pairwise(sizes), signs, parts[1:]):
        room = rounded(last) if sign != "=" else 1e-5 if r"\frac{d}{dx}" in tex else 1e-6
        assert abs(a - b) <= room * max(1, abs(b)) if sign == "=" else abs(a - b) <= room, f"CA{lesson}: {tex} {sizes}"
    return True


def equations(lesson: int):
    for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", text_of(lesson), flags=re.S | re.M):
        left = ""
        for tex in split(found[1]) if found[1] else [found[2]]:
            left = left if tex.startswith("=") else tex.split("=")[0]
            for t in re.split(r"\\qquad(?:\\text\{and\})?(?:\\qquad)?|\\quad(?:\\Rightarrow\\quad)?|, (?=v|h)", left + tex if tex.startswith("=") and found[1] else tex):
                if "=" in t or r"\approx" in t:
                    yield re.sub(r"\((n \\ne -1)\)", "", t).strip().rstrip(",")


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    known: dict = {}
    if lesson == 37:
        known.update({("F", 0): lambda x: x ** 3 / 3})
    count = sum(check_equation(t, lesson, known) for t in equations(lesson))
    assert count >= (0 if lesson == 32 else 2)


# --- tables and text ------------------------------------------------------------

def test_the_tables_are_right():
    for f, anti in table_of(text_of(31), "| Function | Antiderivative |"):
        world = {"n": 2.6, "a": 1.7}
        anti = anti.replace(r"\left\vert x\right\vert", "|x|")
        for x in PLACES:
            assert is_near(value(f, {**world, "x": x}), near_slope(lambda v: value(anti, {**world, "x": v}), x), 1e-6), f
    for strips, left, right, gap in table_of(text_of(33), "| Strips | Left ends | Right ends | Gap |"):
        for said, side in ((left, "left"), (right, "right")):
            exact = run(f"rectangles(x^2, 0, 3, {strips}, {side}) + 0.0")
            assert abs(value(exact.tex) - float(said)) <= rounded(said), (strips, side)
        assert is_near(float(right) - float(left), float(gap)) and is_near(float(gap), 27 / float(strips))
    assert [value(re.split("=", new)[-1]) for _, new in table_of(text_of(39), "| Limit for $`x`$ | Limit for $`u`$ |")] == [5, 9]


def test_what_the_text_says_in_words():
    for line, said in [("rectangles(x^2, 0, 3, 6, left)", "55/8"), ("rectangles(x^2, 0, 3, 6, right)", "91/8"), ("rectangles(x^2, 0, 3, 6, middle)", "143/16"), ("rectangles(x^2, 0, 3, n)", "9(n + 1)(2n + 1)/(2n^2)"),
                       ("integrate(2 - x, 0, 2)", "2"), ("integrate(2 - x, 2, 5)", "-9/2"), ("areabetween(2 - x, 0, 0, 5)", "13/2"), ("integrate(sqrt(4 - x^2), -2, 2)", "2pi"), ("integrate(abs(x - 2), 0, 5)", "13/2"), ("integrate(x^3 - 4x, -2, 0)", "4"),
                       ("integrate(x^2, 0, 1)", "1/3"), ("fromslope(2x, 1, 5)", "x^2 + 4"), ("fromslope(-10, 0, 20)", "20 - 10x"), ("fromslope(-10t + 20, 0, 25)", "-5t^2 + 20t + 25"), ("extremes(-5t^2 + 20t + 25)", "[2]"), ("solve(-5t^2 + 20t + 25 = 0)", "t = -1 or t = 5"),
                       ("diffint(cos(t^3), t, 0, x^2)", "2x*cos(x^6)"), ("diffint(e^(t^2), t, x, 4)", "-e^(x^2)"), ("integrate(sin(x), 0, pi)", "2"), ("solve(x^2 = x + 2)", "x = -1 or x = 2"), ("areabetween(x + 2, x^2)", "9/2"), ("areabetween(x^3, x)", "1/2"),
                       ("integrate(y + 2 - y^2, -1, 2)", "9/2"), ("avgvalue(x^2, 0, 3)", "3"), ("avgvalue(15 + 8sin(pi*t/12), 0, 24)", "15"), ("avgvalue(15 + 8sin(pi*t/12), 0, 12)", "15 + 16/pi"), ("integrate(6t - t^2, 0, 3)", "18"),
                       ("integrate(t^2 - 4t + 3, 0, 4)", "4/3"), ("integrate(abs(t^2 - 4t + 3), 0, 4)", "4"), ("integrate(2x*e^(-x^2), 0, 1)", "1 - 1/e"), ("integrate(e^(-u), 0, 1)", "1 - 1/e")]:
        assert run(line).text == said, f"{line}: {run(line).text}"
    assert abs(1 - 1 / math.e - 0.632) < 5e-4
    for line in ("integrate(cos(x^2))", "integrate(e^(-x^2))", "integrate(1/x^2, -1, 1)"):
        with pytest.raises(MathError):
            run(line)


# --- practice -------------------------------------------------------------------

def check_practice(key: str, problem: str, answer: str, line: str) -> None:
    said = INLINE.findall(answer)
    if line == "int":
        m = INTEGRAL.search(INLINE.search(problem)[1])
        body, letter = m[5].strip(), m[6]
        if not (m[1] or m[2]):
            assert said[0].endswith("+ C"), key
            f = said[0].removesuffix("+ C")
            made = run(f"integrate({typed(body)}, {letter})").text.removesuffix(" + C")
            for x in PLACES:
                want = value(body, {letter: x})
                assert is_near(near_slope(lambda v: value(f, {letter: v}), x), want, 1e-5), f"{key}: {made}"
        else:
            assert is_near(value(said[0]), size(m[0], {}, {}), 1e-6), f"{key}: it's {size(m[0], {}, {})}"
    elif line == "d":
        tex = rf"\frac{{d}}{{dx}} {INTEGRAL.search(problem)[0]}"
        for x in PLACES:
            assert is_near(value(said[0], {"x": x}), size(tex, {"x": x}, {}), 1e-5), f"{key}: {size(tex, {'x': x}, {})}"
    elif line.startswith("ends: "):
        depth, tools = 0, [""]
        for c in line.removeprefix("ends: "):
            depth += (c == "(") - (c == ")")
            if c == "," and not depth:
                tools.append("")
            else:
                tools[-1] += c
        assert [value(s) for s in said[:2]] == [value(run(t).tex) for t in tools], key
    else:
        check_one(key, problem, answer, line)


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    problems, answers = practice(path)
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number in problems:
        key = f"{number_of(path)}.{number}"
        check_practice(key, problems[number], answers[number], LINES[key])


def test_every_line_is_used():
    assert LINES.keys() == {f"{number_of(p)}.{n}" for p in LESSONS for n in practice(p)[0]}
    for lesson, sayings in [*SAYS.items(), *RULES.items()]:
        there = set(equations(lesson))
        assert set(sayings) <= there, (lesson, set(sayings) - there)


def test_the_checks_can_fail():
    for key, problem, answer in [("31.1", r"$`\int x^6 \, dx`$", r"$`6x^5 + C`$"), ("31.4", r"$`\int \dfrac{1}{x^2} \, dx`$", r"$`\dfrac{1}{x} + C`$"), ("38.2", r"$`\int \cos(5x) \, dx`$", r"$`5\sin(5x) + C`$"), ("37.2", r"$`\int_1^3 (2x + 1) \, dx`$", "$`12`$"),
                                 ("36.4", r"$`\int_0^{x^3} e^{t^2} \, dt`$", "$`e^{x^6}`$"), ("42.3", "", "$`5`$"), ("41.4", "", r"$`\dfrac{1}{e}`$"), ("31.1", r"$`\int x^6 \, dx`$", r"$`\dfrac{x^7}{7}`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer, LINES[key])
    for tex, lesson in [(r"\int x^4 \, dx = 4x^3 + C", 31), (r"\int_0^3 x^2 \, dx = 27", 37), (r"\frac{1}{3} \int_0^3 x^2 \, dx = 9", 41), (r"\frac{d}{dx} \int_1^x \sqrt{1 + t^3} \, dt = \sqrt{1 + x}", 36), (r"\int_0^{\pi} \sin x \, dx = \left[\cos x\right]_0^{\pi}", 37),
                        (r"\int \cos(x^2) \cdot 2x \, dx = \int 2\cos u \, du", 38), (r"du = 3x \, dx", 38)]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson, {"u": lambda x: x * x})
