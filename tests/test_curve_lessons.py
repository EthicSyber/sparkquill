"""The lessons about what derivatives are good for are right: every formula, table and answer is worked out again.

A function that a lesson names, such as ``V(x) = ...``, is remembered. Then ``V'(x)`` is checked with two values close to each other, and ``V(2)``
by putting in the number. An equation that is only true at some moment is in ``HOLDS``, with the values of its letters.
"""
import itertools
import math
import re

import pytest

from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_derivative_lessons import check_practice as check_one
from .test_derivative_lessons import near_slope, number_of, practice, text_of
from .test_limit_lessons import agree, comes_to
from .test_math_lessons import BLOCK, CALCULUS, INLINE
from .test_matrix_lessons import split
from .texmath import is_near, value

UNIT = range(16, 30)
LESSONS = [p for p in CALCULUS if number_of(p) in UNIT]
PLACES = (0.21, 0.35, 0.44)

NAMED = re.compile(r"^\s*([fVRSTCAP])('*)\(([a-z])\)\s*$")
WITH_VALUES = re.compile(r"([fVRSTCAP])('*)\((-?[\d.]+)\)")
WORDS = re.compile(r"\\(le|ge|text|begin|sum)(?![a-z])|[<>]|\\lim \\frac")

at = lambda **v: [v]  # noqa: E731
RIVER = [{"x": x, "y": 120 - 2 * x, "A": x * (120 - 2 * x)} for x in (10, 30, 47)]
CAN = [{"r": r, "h": 16 / r ** 2, "S": 2 * math.pi * r * r + 32 * math.pi / r} for r in (0.7, 2, 3.1)]
#: Equations that are true at a moment, or for the numbers of an example, with the values of the letters there.
HOLDS = {
    20: {"y = x + 1": at(x=1e9, y=1e18 / (1e9 - 1))},
    21: {"3c^2 = 4": at(c=2 / math.sqrt(3)), r"c = \frac{2}{\sqrt{3}} \approx 1.15": at(c=2 / math.sqrt(3))},
    23: {"2x + y = 120": RIVER, "y = 120 - 2x": RIVER, r"A = x \cdot y = x(120 - 2x) = 120x - 2x^2": RIVER, r"A = x \cdot y": RIVER, "y = 60": RIVER[1:2], "x = 30": RIVER[1:2],
         r"\pi r^2 h = 16\pi": CAN, r"h = \frac{16}{r^2}": CAN, r"S = 2\pi r^2 + 2\pi r h = 2\pi r^2 + \frac{32\pi}{r}": CAN, "r^3 = 8": CAN[1:2], "r = 2": CAN[1:2], "h = 4": CAN[1:2],
         r"5x = 3\sqrt{x^2 + 16}": at(x=3), "16x^2 = 144": at(x=3)},
    24: {"x^2 + y^2 = 25": at(x=3, y=4), r"2x\frac{dx}{dt} + 2y\frac{dy}{dt} = 0": at(x=3, y=4, p=1, q=-3 / 4), r"\frac{dx}{dt} = 1": at(p=1), r"\frac{dy}{dt} = -\frac{3}{4}": at(q=-3 / 4),
         r"2 \cdot 3 \cdot 1 + 2 \cdot 4 \cdot \frac{dy}{dt} = 0": at(q=-3 / 4), r"V = \frac{4}{3}\pi r^3": at(V=4 / 3 * math.pi * 125, r=5), r"\frac{dV}{dt} = 4\pi r^2 \frac{dr}{dt}": at(u=100, r=5, v=1 / math.pi),
         r"100 = 4\pi \cdot 25 \cdot \frac{dr}{dt}": at(v=1 / math.pi), "3^2 + y^2 = 25": at(y=4)},
    25: {"V = s^3": at(V=1000, s=10), "3s^2 = 300": at(s=10)},
    26: {"x^3 + x = 1": at(x=0.6823278038280193), r"\cos x = x": at(x=0.7390851332151607)},
    28: {"20 - 0.06x = 4 + 0.02x": at(x=200)},
}
#: Rules, questions and places, which have no value to work out. What they say is checked by the examples and by ``run`` below.
SAYS = {
    16: {"x = 0.5", "x = 1.5", "y = x^3 - 3x"}, 17: {"x = 1", "x = 3"}, 18: {"f''(c) = 0"}, 19: {"f'(x) = 0"}, 20: {"x = 1"}, 21: {r"f'(c) = \frac{f(b) - f(a)}{b - a}"},
    22: {"x = 6", "x = 2", "p = 3", "f'(x) = 0"}, 23: {"x = 3"}, 25: {r"y = \sqrt{x}", r"f(x) \approx f(a) + f'(a) \cdot (x - a)"}, 26: {r"x_{\text{next}} = x - \frac{f(x)}{f'(x)}", "f'(x) = 0", "= 0"},
    27: {r"\lim \frac{f(x)}{g(x)} = \lim \frac{f'(x)}{g'(x)}", r"\lim_{x \to \infty} \frac{x^2}{e^x} = \lim_{x \to \infty} \frac{2x}{e^x} = \lim_{x \to \infty} \frac{2}{e^x} = 0"}, 28: {"x = 200", "x = 300", "R'(x) = C'(x)"}, 29: {"R'(x) = C'(x)"},
}
#: How each practice problem is solved. "range:" is an inequality for x, and the rest is as in test_derivative_lessons.py.
LINES = {
    "16.1": "range: climbs(x^2 - 6x + 5)", "16.2": "range: solve(diff(x^3 - 12x) < 0)", "16.3": "range: solve((x - 1)(x + 4) < 0)", "16.4": "word: solve(diff(x^3 + x) < 0) -> no solution -> No.", "16.5": "range: climbs(e^x - x)",
    "16.6": "word: climbs(1/x) -> nowhere -> No.", "16.7": "range: solve(diff(x*ln(x)) < 0)", "16.8": "range: solve(diff(30t - 5t^2) < 0)",
    "17.1": "places: solve(diff(x^2 - 8x + 3) = 0)", "17.2": "hill: x^3 - 3x^2", "17.3": "low: x^3 - 3x^2", "17.4": "word: solve((x - 2)^2*(x + 1) > 0) -> -1 < x < 2 or x > 2 -> $`-1`$", "17.5": "word: solve((x - 2)^2*(x + 1) > 0) -> -1 < x < 2 or x > 2 -> A terrace.",
    "17.6": "valley: x + 9/x", "17.7": "low: x + 9/x", "17.8": "high: x*e^(-x)", "17.9": "valley: abs(x - 5)",
    "18.1": "word: diff(5 - x^2, x, 2) -> -2 -> Downward", "18.2": "places: solve(diff(x^3 - 9x^2, x, 2) = 0)", "18.3": "range: solve(diff(x^4 - 6x^2, x, 2) < 0)", "18.4": "subs(diff(x^3 - 12x, x, 2), x = 2)",
    "18.5": "word: extremes(x^3 - 12x) -> [-2, 2] -> A valley.", "18.6": "word: -3 < 0 -> true -> A hill.", "18.7": "places: solve(diff(x^4 - 24x^2, x, 2) = 0)", "18.8": "word: solve(diff(x^6, x, 2) < 0) -> no solution -> No.",
    "19.1": "least: x^2 - 4x, 0, 5", "19.2": "most: x^2 - 4x, 0, 5", "19.3": "most: x^3 - 3x, 0, 3", "19.4": "least: x^3 - 3x, 0, 3", "19.5": "least: x - 2sqrt(x), 0, 9", "19.6": "most: abs(x - 2), 0, 5", "19.7": "least: x + 4/x, 1, 8", "19.8": "most: sin(x) + cos(x), 0, pi",
    "19.9": "most: 20 + 120x - 20x^2, 0, 2",
    "20.1": "places: solve(x^3 - 3x^2 = 0)", "20.2": "places: solve(diff(x^3 - 3x^2, x, 2) = 0)", "20.3": "high: 1/(x^2 + 1)", "20.4": "line: 0x + 2", "20.5": "word: solve(diff(sqrt(x), x, 2) < 0) -> x > 0 -> It climbs, but flattens out.", "20.6": "places: solve(diff(x*e^(-x), x, 2) = 0)",
    "20.7": "count: x^4 - 2x^2", "20.8": "high: x + 1/x",
    "21.1": "places: meanvalue(x^2, 0, 6)", "21.2": "places: meanvalue(x^3, 0, 3)", "21.3": "places: meanvalue(sqrt(x), 0, 4)", "21.4": "places: meanvalue(1/x, 1, 4)", "21.5": "places: meanvalue(ln(x), 1, e)",
    "21.6": "word: meanvalue(x^2 - 11x, 2, 9) -> x = 11/2 -> A level place.", "21.7": "4 + 3*5", "21.8": "45/(1/2)",
    "22.1": "most: x*(30 - x), 0, 30", "22.2": "low: x + 25/x", "22.3": "best: x*(18 - 2x)^2, 0, 9", "22.4": "most: x*(18 - 2x)^2, 0, 9", "22.5": "most: 2x*(12 - x^2), 0, sqrt(12)", "22.6": "best: x*(400 - 50x), 0, 8", "22.7": "most: x*(400 - 50x), 0, 8",
    "22.8": "best: x - x^2, 0, 1",
    "23.1": "most: x*(200 - 2x), 0, 100", "23.2": "low: 2x + 72/x", "23.3": "low: x + 64/x", "23.4": "low: x^2 + 128/x", "23.5": "32/4^2", "23.6": "valley: 2pi*x^2 + 108pi/x", "23.7": "valley: (x - 3)^2 + x", "23.8": "valley: sqrt(x^2 + 64)/3 + (20 - x)/5",
    "24.1": "subs(diff(pi*(5 + 2t)^2), t = 0)", "24.2": "subs(diff((10 + 3t)^2), t = 0)", "24.3": "subs(diff((4 + t)^3), t = 0)", "24.4": "subs(diff(sqrt(169 - (5 + 2t)^2)), t = 0)", "24.5": "subs(diff(sqrt((3 + 40t)^2 + (4 + 30t)^2)), t = 0)",
    "24.6": "subs(diff((3 + 2t)^2), t = 0)", "24.7": "36pi/(4pi*3^2)", "24.8": "3/2*3/2",
    "25.1": "about: sqrt(x), 9, 9.3", "25.2": "about: cbrt(x), 8, 8.3", "25.3": "about: sin(x), 0, 0.05", "25.4": "about: x^50, 1, 1.002", "25.5": "about: ln(x), 1, 1.04", "25.6": "about: 1/x, 2, 1.98", "25.7": "word: 3.05 > sqrt(9.3) -> true -> Too large",
    "25.8": "subs(diff(pi*r^2), r = 20)*0.1", "25.9": "2*2",
    "26.1": "2 - (2^2 - 3)/4", "26.2": "word: round(7/4 - ((7/4)^2 - 3)/(7/2), 4) -> 17321/10000 -> $`1.7321`$", "26.3": "2 - (2^3 - 10)/12", "26.4": "2 - 1/5", "26.5": "1 - 1/4", "26.6": "1 - (e - 3)/e", "26.7": "word: subs(diff(x^2 - 4x + 1), x = 2) -> 0 -> The tangent is level",
    "26.8": "word: 5 - (2*5 - 6)/2 -> 3 -> $`1`$",
    "27.1": "limit(sin(5x)/x, x, 0)", "27.2": "limit((e^(3x) - 1)/(2x), x, 0)", "27.3": "limit(ln(x)/(x - 1), x, 1)", "27.4": "limit((x^3 - 8)/(x - 2), x, 2)", "27.5": "limit((x - sin(x))/x^3, x, 0)", "27.6": "limit(x/e^x, x, inf)", "27.7": "limit(sqrt(x)*ln(x), x, 0, right)",
    "27.8": "limit((1 + 3/x)^x, x, inf)", "27.9": "limit((x + 3)/(x + 1), x, 0)",
    "28.1": "same: diff(200 + 3x + 0.05x^2)", "28.2": "subs(diff(200 + 3x + 0.05x^2), x = 40)", "28.3": "3*41 + 0.05*41^2 - 3*40 - 0.05*40^2", "28.4": "subs(diff(50x - 0.5x^2), x = 30)", "28.5": "word: 12 - 9 -> 3 -> Yes.", "28.6": "best: 40x - 0.5x^2 - 100, 0, 100",
    "28.7": "most: 40x - 0.5x^2 - 100, 0, 100", "28.8": "valley: 100/x + 2 + x",
    "29.1": "range: solve(diff(x^3 - 27x) < 0)", "29.2": "high: x^3 - 27x", "29.3": "places: solve(diff(x^3 + 6x^2 - x, x, 2) = 0)", "29.4": "most: x^4 - 8x^2, -1, 3", "29.5": "places: meanvalue(x^2 + x, 1, 5)", "29.6": "most: x*(30 - x), 0, 30",
    "29.7": "subs(diff(pi*(8 + t/2)^2), t = 0)", "29.8": "about: sqrt(x), 25, 25.4", "29.9": "3 - (3^2 - 7)/6", "29.10": "limit(ln(1 + 4x)/x, x, 0)",
}


# --- the text -------------------------------------------------------------------

def put_in(tex: str, known: dict) -> str:
    """An equation with the values of ``f(2)`` and ``f'(2)`` in the place of their names."""
    def number(m) -> str:
        return f"({known[m[1], len(m[2])](float(m[3])):.15f})"
    return WITH_VALUES.sub(number, tex)


def rounded(tex: str) -> float:
    """How far off a rounded number may be: half of its last place."""
    return 0.5000001 * 10 ** -len(tex.strip().partition(".")[2])


def check_equation(tex: str, lesson: int, known: dict) -> bool:
    """Checks one equation, and says whether there was something to check. ``known`` has the functions that the lesson has named."""
    tex = tex.strip()
    if tex in SAYS.get(lesson, ()) or WORDS.search(tex):
        return False
    if r"\lim" in tex:
        values = [v for part in tex.split("=") for v in comes_to(part, {})]
        assert all(agree(a, b, 1e-2) for a, b in itertools.pairwise(values)), f"CA{lesson}: {tex}"
        return True
    parts = [p.strip() for p in re.split(r"=|\\approx", tex)]
    if m := NAMED.match(parts[0]):
        name, order, letter = m[1], len(m[2]), m[3]
        if tex == "P(x) = R(x) - C(x)":  # the profit of CA28
            known[name, 0] = lambda x: known["R", 0](x) - known["C", 0](x)
            return False
        if tex == "P'(x) = R'(x) - C'(x) = 0":  # at the best place
            known[name, 1] = lambda x: near_slope(known[name, 0], x)
            return is_near(known["R", 1](200), known["C", 1](200))
        runs = [lambda x, p=p: value(p, {letter: x}) for p in parts[1:]]
        for x in PLACES:
            assert all(is_near(r(x), runs[0](x)) for r in runs), f"CA{lesson}: {tex}"
            assert not order or is_near(runs[0](x), near_slope(known[name, order - 1], x), 1e-5), f"CA{lesson}: {tex}"
        known[name, order] = runs[-1]
        if not order:
            for k in range(1, 3):
                known.pop((name, k), None)
        return bool(order) or len(runs) > 1
    worlds = HOLDS.get(lesson, {}).get(tex)
    if worlds is None:
        parts, worlds = [put_in(p, known) for p in parts], [{}]
    signs = re.findall(r"=|\\approx", tex)
    for world in worlds:
        speeds = {r"\frac{dx}{dt}": "p", r"\frac{dy}{dt}": "q", r"\frac{dV}{dt}": "u", r"\frac{dr}{dt}": "v"}
        sizes = [value(re.sub("|".join(map(re.escape, speeds)), lambda m: f" {speeds[m[0]]} ", p), world) for p in parts]
        for (a, b), sign, last in zip(itertools.pairwise(sizes), signs, parts[1:]):
            if sign == "=":
                assert is_near(a, b), f"CA{lesson}: {tex}"
            elif re.fullmatch(r"-?[\d.]+", last):
                assert abs(a - b) <= rounded(last), f"CA{lesson}: {tex}"
            else:
                assert abs(a - b) < 1e-3, f"CA{lesson}: {tex}"
    return True


def equations(lesson: int):
    for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", text_of(lesson), flags=re.S | re.M):
        left = ""
        for tex in split(found[1]) if found[1] else [found[2]]:
            left = left if tex.startswith("=") else tex.split("=")[0]
            yield from (t for t in re.split(r"\\qquad", left + tex if tex.startswith("=") and found[1] else tex) if "=" in t or r"\approx" in t)


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    known: dict = {("S", 0): lambda r: 2 * math.pi * r * r + 32 * math.pi / r}  # the can of CA23, which isn't written with S(r)
    if lesson == 28:
        assert "$`P(x) = R(x) - C(x)`$" in text_of(28)
    count = sum(check_equation(t, lesson, known) for t in equations(lesson))
    assert count > 0 or lesson == 19


def table_of(text: str, head: str) -> list[list[str]]:
    rows = text.split(head)[1].split("\n\n")[0].splitlines()[2:]
    return [[(INLINE.search(c) or [c, c])[1].strip() for c in r.strip("| ").split(" | ")] for r in rows]


def table(lesson: int, head: str) -> list[list[str]]:
    return table_of(text_of(lesson), head)


def test_the_tables_are_right():
    slope = lambda x: 3 * x * x - 3  # noqa: E731
    rows = table(16, "| Piece | Test number | $`f'`$ there | The curve |")
    assert len(rows) == 3
    for _, x, d, word in rows:
        assert slope(float(x)) == float(d) and word == ("climbs" if float(d) > 0 else "falls")
    rows = table(19, "| $`x`$ | $`f(x)`$ | |")
    values = [float(x) ** 3 - 12 * float(x) + 2 for x, *_ in rows]
    assert [float(r[1]) for r in rows] == values == [11, 18, -14, 67]
    rows = table(26, "| Step | $`x`$ | Next |")
    x = 1.0
    for _, said, after in rows:
        assert abs(float(said) - x) < 1e-7
        x -= (x * x - 2) / (2 * x)
        end = after.split("=")
        assert abs(float(end[-1]) - x) <= rounded(end[-1]) and (len(end) == 1 or abs(value(end[0]) - x) < 1e-7)
    for f, about in table(25, "| Function | About |"):
        world = {"x": 1e-4, "n": 2.6}
        assert abs(value(f, world) - value(about, world)) < 1e-7, f


def test_what_the_text_says_in_words():
    for line, said in [("climbs(x^3 - 3x)", "x < -1 or x > 1"), ("climbs(x + 4/x)", "x < -2 or x > 2"), ("climbs(x^3)", "all real numbers"), ("extremes(x^3 - 6x^2 + 9x + 1)", "[1, 3]"), ("extremes(x^4/4 - x^3 + 2)", "[0, 3]"), ("extremes(abs(x))", "[0]"),
                       ("bends(x^3 - 6x^2 + 9x + 1)", "[2]"), ("extremes(x^3 - 12x + 2, -3, 5)", "[-14, 67]"), ("extremes(x/(x^2 + 1))", "[-1, 1]"), ("bends(x/(x^2 + 1))", "[-sqrt(3), 0, sqrt(3)]"), ("extremes(x^2/(x - 1))", "[0, 2]"),
                       ("bends(x^2/(x - 1))", "none"), ("150/1.25", "120"), ("extremes(x*(12 - 2x)^2, 0, 6)", "[0, 128]"), ("extremes(120x - 20x^2, 0, 6)", "[0, 180]"), ("120 - 20*3", "60"), ("extremes(120x - 2x^2, 0, 60)", "[0, 1800]"), ("extremes(2x^2 + 32/x)", "[2]"),
                       ("round(sqrt(3^2 + 16)/3 + 7/5, 2)", "307/100"), ("round(4/3 + 10/5, 2)", "333/100"), ("round(sqrt(116)/3, 2)", "359/100"), ("round(sqrt(4.1), 6)", "1012423/500000"), ("linearize(sqrt(x), 4, 16)", "5"), ("20 - 0.03*200", "14"),
                       ("extremes(20x - 0.03x^2 - 900 - 4x - 0.01x^2, 0, 400)", "[-900, 700]"), ("extremes(900/x + 4 + 0.01x, 1, 1000)", "[10, 90401/100]"), ("limit(x*ln(1 + 1/x), x, inf)", "1"), ("climbs(x^3 - 6x^2 + 32)", "x < 0 or x > 4"),
                       ("extremes(x^3 - 6x^2 + 32, -1, 5)", "[0, 32]"), ("subs(diff(x^3 - 6x^2 + 32), x = 1)", "-9"), ("bends(x^3 - 6x^2 + 32)", "[2]"), ("limit(x^100/e^x, x, inf)", "0"), ("limit(x^2/e^x, x, inf)", "0"), ("limit(2x/e^x, x, inf)", "0"), ("limit(2/e^x, x, inf)", "0")]:
        assert run(line).text == said, f"{line}: {run(line).text}"
    assert run("newton(x^3 + x = 1, 1)").text == "0.6823278038"
    guess = 0.0
    for want in (1, 0, 1, 0):
        guess -= (guess ** 3 - 2 * guess + 2) / (3 * guess ** 2 - 2)
        assert guess == want


# --- practice -------------------------------------------------------------------

def listed(text: str) -> list[str]:
    return [v.strip() for v in text.strip("[]").split(",")] if text != "none" else []


def shown(text: str) -> float:
    return compile_real(expr(text))({})


def check_practice(key: str, problem: str, answer: str, line: str) -> None:
    what, _, about = line.partition(": ") if re.match(r"[a-z]+: ", line) else ("", "", line)
    said = INLINE.findall(answer)
    if what == "range":
        ours, theirs = (re.split(r"\s*([<>])\s*", t) for t in (said[0], run(about).text))
        assert ours[1::2] == theirs[1::2], f"{key}: {run(about).text}"
        assert all(a == b or is_near(value(a), shown(b)) for a, b in zip(ours[::2], theirs[::2], strict=True)), f"{key}: {run(about).text}"
    elif what in ("hill", "valley", "high", "low", "count"):
        found = run(f"extremes({about})").to_dict()["table"]["rows"]
        kind = {"hill": "maximum", "high": "maximum", "valley": "minimum", "low": "minimum"}.get(what)
        if kind == "minimum" and re.search(r"/x", about):  # only x > 0 makes sense
            found = [r for r in found if shown(r[0]) > 0]
        want = [r[0 if what in ("hill", "valley") else 1] for r in found if r[2] == kind]
        assert is_near(value(said[0]), float(len(found)) if what == "count" else shown(want[0])), f"{key}: {found}"
        assert what == "count" or len(want) == 1
    elif what in ("least", "most", "best"):
        found = run(f"extremes({about})")
        ends = [shown(v) for v in listed(found.text)]
        assert is_near(value(said[0]), ends[what == "most"]) if what != "best" else [shown(r[0]) for r in found.to_dict()["table"]["rows"] if "highest" in r[2]] == [value(said[0])], f"{key}: {found.text}"
    elif what == "places":
        ours = [value(t.split("=")[-1]) for t in INLINE.findall(answer.partition(". ")[0])]
        assert ours == pytest.approx([shown(t.split(" = ")[1]) for t in run(about).text.split(" or ")]), f"{key}: {run(about).text}"
    elif what == "about":
        assert is_near(value(said[0]), shown(run(f"linearize({about})").text)), f"{key}: {run(f'linearize({about})').text}"
    elif what == "line":
        assert said == ["y = 2"] and run("limit((2x + 1)/(x - 3), x, inf)").text == "2"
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
    for lesson, sayings in [*SAYS.items(), *HOLDS.items()]:
        there = {t.strip() for t in equations(lesson)}
        assert set(sayings) <= there, (lesson, set(sayings) - there)


def test_the_checks_can_fail():
    for key, answer in [("16.1", "$`x < 3`$"), ("16.7", r"$`0 < x < \dfrac{1}{2}`$"), ("17.2", "$`2`$"), ("17.3", "$`0`$"), ("18.8", "Yes."), ("19.9", "$`200`$"), ("20.7", "$`2`$"), ("21.3", "$`2`$"), ("22.8", "$`1`$"), ("23.7", "$`3`$"), ("24.4", r"$`\dfrac{5}{6}`$"),
                        ("25.6", "$`0.495`$"), ("27.9", "$`1`$"), ("28.6", "$`50`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, "", answer, LINES[key])
    for tex, lesson in [("f'(x) = 3x^2 + 3", 16), (r"3c^2 = 4", 23), (r"V(2) = 100", 22), (r"\lim_{x \to 0} \frac{e^x - 1}{\sin 2x} = 1", 27), (r"\frac{1}{\pi} \approx 0.33", 24), (r"\frac{dy}{dt} = \frac{3}{4}", 24)]:
        with pytest.raises((AssertionError, KeyError)):
            check_equation(tex, lesson, {("f", 0): lambda x: x ** 3 - 3 * x, ("V", 0): lambda x: x * (12 - 2 * x) ** 2})
