r"""The lessons about differential equations are right: every solution, formula, table and answer is worked out again.

A solution is put back into its equation with plain numbers. Its derivatives are measured with small steps, so neither ``dsolve`` nor the
rules for derivatives have a say in it. A solution with ``C`` has to work for several numbers ``C``, and one with ``A`` and ``B`` has to
reach every height and every slope at the start.
"""
import itertools
import math
import re

import pytest

from sparkquill.mathkit import run

from .test_curve_lessons import rounded, table_of
from .test_derivative_lessons import number_of, practice, text_of
from .test_math_lessons import BLOCK, CALCULUS, INLINE
from .texmath import is_near, letters, value

UNIT = range(76, 92)
LESSONS = [p for p in CALCULUS if number_of(p) in UNIT]
#: An equation in a lesson, the starts that go with it, and a solution. All of them stand in the lesson.
SOLVED = {
    76: [("y' = 2y", "", "y = e^{2x}"), ("x y' + y = 0", "", r"y = \frac{5}{x}"), ("y' = 2y", "", "y = C e^{2x}"), ("y' = 2y", "y(0) = 3", "y = 3e^{2x}"), ("y' = 2x", "", "y = x^2 + C")],
    77: [("y' = x - y", "", "y = x - 1")],
    79: [("y' = x y", "", "y = C e^{x^2/2}"), (r"y' = -\frac{x}{y}", "y(0) = 5", r"y = \sqrt{25 - x^2}"), ("y' = y^2", "", r"y = -\frac{1}{x + C}"), ("y' = y^2", "y(0) = 1", r"y = \frac{1}{1 - x}"), ("y' = y^2", "", "y = 0")],
    80: [("y' = k y", "", "y = y_0 e^{kt}"), ("y' = ky", "", "y = C e^{kt}")],
    81: [("T' = -k(T - 20)", "", "T = 20 + C e^{-kt}"), ("y' = k(y - a)", "", "y = a + C e^{kt}"), ("v' = 10 - 0.5v", "", "v = 20 + C e^{-0.5t}"), ("v' = -0.5(v - 20)", "", "v = 20 - 20e^{-0.5t}")],
    82: [(r"P' = r P \left(1 - \frac{P}{K}\right)", "", r"P = \frac{K}{1 + C e^{-rt}}"), ("P' = rP", "", "P = 0")],
    84: [("x y' + y = x^2", "", r"y = \frac{x^2}{3} + \frac{C}{x}"), ("y' + y = x", "", "y = x - 1 + C e^{-x}"), ("y' + 2x y = 4x", "", "y = 2 + C e^{-x^2}")],
    85: [(r"Q' = 150 - \frac{Q}{20}", "", r"Q = 3000 - 3000e^{-t/20}"), (r"Q' = 60 - \frac{2Q}{100 + t}", "Q(0) = 0", r"Q = 20(100 + t) - \frac{20 \cdot 100^3}{(100 + t)^2}"), ("I' + 5I = 15", "I(0) = 0", "I = 3 - 3e^{-5t}")],
    86: [(r"y' = \frac{y}{x} + \frac{y^2}{x^2}", "", r"y = -\frac{x}{\ln x + C}"), ("x v' = v^2", "", r"v = -\frac{1}{\ln x + C}"), ("y' + y = e^x y^2", "", r"y = \frac{1}{(C - x)e^x}"), ("v' - v = -e^x", "", "v = (C - x)e^x"),
         ("y' = (x + y)^2", "", r"y = \tan(x + C) - x")],
    87: [("y'' - y' - 6y = 0", "", "y = A e^{3x} + B e^{-2x}"), ("y'' - y' - 6y = 0", "y(0) = 1, y'(0) = 8", "y = 2e^{3x} - e^{-2x}"), ("y'' - 4y' + 4y = 0", "", "y = (A + B x) e^{2x}")],
    88: [(r"y'' + \omega^2 y = 0", "", r"y = A \cos(\omega x) + B \sin(\omega x)"), ("y'' + 9y = 0", "y(0) = 2, y'(0) = 3", r"y = 2\cos(3x) + \sin(3x)"), ("y'' + 2y' + 5y = 0", "", r"y = e^{-x}\left(A \cos(2x) + B \sin(2x)\right)")],
    89: [("y'' + 3y' + 2y = 4x", "", "y = 2x - 3 + A e^{-x} + B e^{-2x}"), ("y'' - y = 6e^x", "", "y = 3x e^x + A e^x + B e^{-x}")],
    90: [(r"y'' + 4y = 4\cos(2x)", "y(0) = 0, y'(0) = 0", r"y = x \sin(2x)")],
    91: [(r"P' = 0.5P\left(1 - \frac{P}{1000}\right)", "", r"P = \frac{1000}{1 + 99e^{-0.5t}}")],
}
#: A line between x and y with a C: what's on its two sides may only differ by a number that stays the same along every solution.
BETWEEN = {
    79: [("y' = x y", r"\ln\left\vert y\right\vert = \frac{x^2}{2} + C"), (r"y' = -\frac{x}{y}", r"\frac{y^2}{2} = -\frac{x^2}{2} + C"), (r"y' = -\frac{x}{y}", "x^2 + y^2 = 2C"), ("y' = y^2", r"-\frac{1}{y} = x + C")],
    82: [(r"P' = r P \left(1 - \frac{P}{K}\right)", r"\ln P - \ln(K - P) = rt + C")],
    84: [("x y' + y = x^2", r"x y = \frac{x^3}{3} + C"), ("y' + y = x", "e^x y = x e^x - e^x + C"), ("y' + 2x y = 4x", "e^{x^2} y = 2e^{x^2} + C")],
    85: [(r"Q' = 60 - \frac{2Q}{100 + t}", "(100 + t)^2 Q = 20(100 + t)^3 + C")],
    86: [("x v' = v^2", r"-\frac{1}{v} = \ln x + C")],
}


def along(letter: str, solution, x: float, other: str) -> dict:
    """A solution and what its derivatives come to at one place."""
    h = 1e-3
    a, b, c, d, e = (solution(x + k * h) for k in (-2, -1, 0, 1, 2))
    return {other: x, letter: c, letter + "'": (a - 8 * b + 8 * d - e) / (12 * h), letter + "''": (-a + 16 * b - 30 * c + 16 * d - e) / (12 * h * h)}


#: Lines that are true for certain numbers.
NUMBERS = {"x": 0.7, "r": 0.4, "K": 6.0, "k": 0.3, "C": 1.3, "omega": 1.7, "w": 1.4, "t": 0.9, "i": 1j}
E2 = along("y", lambda v: v * math.exp(2 * v), 0.7, "x")
_v = along("v", lambda v: v * v + 1, 0.7, "x")
_y = along("y", lambda v: v * (v * v + 1), 0.7, "x")
TRUE = {
    76: [(r"x \cdot \left(-\frac{5}{x^2}\right) + \frac{5}{x} = -\frac{5}{x} + \frac{5}{x} = 0", {})],
    77: [("3 - 1 = 2", {}), ("1 - 3 = -2", {}), ("x - y = x - (x - 1) = 1", {"y": -0.3})],
    78: [("0 + 1 = 1", {}), (r"y(1) \approx 2.88", {"y": lambda x: 2.8828125}), (r"2e - 2 \approx 3.44", {}), (r"1 - 10 \cdot 0.25 = -1.5", {})],
    79: [(r"\left\vert y\right\vert = e^{x^2/2 + C} = e^C \cdot e^{x^2/2}", {"y": -math.exp(0.7 ** 2 / 2 + 1.3)}), (r"\frac{y'}{y} = x", along("y", lambda x: 3 * math.exp(x * x / 2), 0.7, "x"))],
    80: [(r"t_2 = \frac{\ln 2}{k} \approx \frac{0.693}{k}", {"t2": math.log(2), "k": 1}), (r"\frac{0.693}{0.05} \approx 13.9", {}), ("72 : 6 = 12", {}), ("600 = 200 e^{3k}", {"k": math.log(3) / 3}), (r"3k = \ln 3", {"k": math.log(3) / 3}),
         (r"k = \frac{\ln 3}{3} \approx 0.366", {"k": math.log(3) / 3}), (r"200 e^{5 \cdot \ln(3)/3} = 200 \cdot 3^{5/3} \approx 1248", {}), ("0.3 = e^{-kt}", {"k": math.log(2) / 5730, "t": 9952.8126}), (r"k = \frac{\ln 2}{5730}", {"k": math.log(2) / 5730}),
         (r"t = \frac{-\ln 0.3}{\ln 2} \cdot 5730 \approx 9953", {"t": 5730 * math.log2(1 / 0.3)}), (r"e^{0.05} \approx 1.0513", {}), (r"k = \ln 1.05 \approx 0.0488", {"k": math.log(1.05)}), ("e^{kt} = 2", {"k": math.log(2) / 0.9})],
    81: [("50 = 70 e^{-5k}", {"k": math.log(1.4) / 5}), (r"k = \frac{\ln 1.4}{5} \approx 0.0673", {"k": math.log(1.4) / 5}), ("20 = 70 e^{-kt}", {"k": math.log(1.4) / 5, "t": 5 * math.log(3.5) / math.log(1.4)}),
         (r"t = \frac{\ln 3.5}{k} \approx 18.6", {"k": math.log(1.4) / 5, "t": 5 * math.log(3.5) / math.log(1.4)}), ("T - 20 = C e^{-kt}", {"T": 20 + 1.3 * math.exp(-0.27)}), ("10 = 0.5v", {"v": 20})],
    82: [(r"\frac{K - P}{P} = C e^{-rt}", {"P": 6 / (1 + 1.3 * math.exp(-0.36))}), ("9e^{-0.4t} = 1", {"t": math.log(9) / 0.4}), (r"t = \frac{\ln 9}{0.4} \approx 5.5", {"t": math.log(9) / 0.4}), (r"0.4 \cdot 250 \cdot \frac{1}{2} = 50", {}), (r"C = \frac{K - P_0}{P_0}", {"C": 9, "K": 500, "P0": 50})],
    83: [("P^2 - 10P + 16 = 0", {"P": 2}), ("P^2 - 10P + 16 = 0", {"P": 8}), ("(P - 2)(P - 8) = 0", {"P": 8}), ("f(y) = 3y - y^2", {"y": 0.7, "f": lambda y: y * (3 - y)}), ("f'(y) = 3 - 2y", {"y": 0.7, "f'": lambda y: (lambda f: (f(y + 1e-4) - f(y - 1e-4)) / 2e-4)(lambda v: v * (3 - v))}),
         ("f'(0) = 3", {"f'": lambda y: 3 - 2 * y}), ("f'(3) = -3", {"f'": lambda y: 3 - 2 * y})],
    84: [("m' = m p", {"m": math.exp(1.4), "p": 2, "m'": 2 * math.exp(1.4)}), (r"m = e^{2 \ln x} = x^2", {"m": 0.49})],
    85: [(r"5 \cdot 30 = 150", {}), (r"C = -20 \cdot 100^3", {"C": -2e7})],
    86: [("y' = v + x v'", {**_v, "y'": _y["y'"]}), (r"-v' + v = e^x", along("v", lambda v: (2 - v) * math.exp(v), 0.7, "x")), (r"v' = -\frac{y'}{y^2}", {**along("y", math.exp, 0.7, "x"), "v'": -math.exp(-0.7)}), ("v' = 1 + y' = 1 + v^2", {"y'": 0.49, "v": 0.7, "v'": 1.49}),
         (r"\frac{y'}{y^2} + \frac{1}{y} = e^x", along("y", lambda v: 1 / ((2 - v) * math.exp(v)), 0.7, "x")), ("v + x v' = v + v^2", {"v": -1 / (math.log(0.7) + 1.3), "v'": 1 / (math.log(0.7) + 1.3) ** 2 / 0.7})],
    87: [("r^2 e^{rx} - r e^{rx} - 6 e^{rx} = 0", {"r": 3}), ("r^2 e^{rx} - r e^{rx} - 6 e^{rx} = 0", {"r": -2}), ("r^2 - r - 6 = 0", {"r": 3}), ("r^2 - r - 6 = 0", {"r": -2}), ("(r - 3)(r + 2) = 0", {"r": -2}), ("A + B = 1", {"A": 2, "B": -1}), ("3A - 2B = 8", {"A": 2, "B": -1}),
         ("(r - 2)^2 = 0", {"r": 2}), ("4x + 4 - 4(2x + 1) + 4x = 0", {}), ("y = x e^{2x}", E2), ("y' = (2x + 1)e^{2x}", E2), ("y'' = (4x + 4)e^{2x}", E2)],
    88: [(r"e^{i\omega x} = \cos(\omega x) + i \sin(\omega x)", {}), ("r^2 + 2r + 5 = 0", {"r": -1 + 2j}), ("r^2 + 2r + 5 = 0", {"r": -1 - 2j}), ("3B = 3", {"B": 1})],
    89: [("3K + 2(Kx + L) = 4x", {"K": 2, "L": -3}), ("2K = 4", {"K": 2}), ("3K + 2L = 0", {"K": 2, "L": -3}), ("K = -2L", {"K": -2, "L": 1}), ("8L + 2L = 10", {"L": 1}), ("K e^x - K e^x = 0", {"K": 3}), ("2K e^x = 6e^x", {"K": 3}),
         ("y'' = K(x + 2)e^x", {**along("y", lambda x: 3 * x * math.exp(x), 0.7, "x"), "K": 3})],
    90: [("K(4 - w^2) = 1", {"K": 1 / (4 - 1.96)}), (r"K = \frac{1}{4 - w^2}", {"K": 1 / (4 - 1.96)}), (r"-4K \sin(2x) + 4L \cos(2x) = 4 \cos(2x)", {"K": 0, "L": 1}), (r"-0.4K \sin(2x) + 0.4L \cos(2x) = \cos(2x)", {"K": 0, "L": 2.5})],
    91: [(r"C = \frac{990}{10} = 99", {"C": 99}), ("99e^{-0.5t} = 1", {"t": 2 * math.log(99)}), (r"t = 2 \ln 99 \approx 9.2", {"t": 2 * math.log(99)})],
}
#: Rules for any function, the same line with other letters, and integrals that are checked by the line behind them.
SAYS = {
    79: {r"\int \frac{1}{y} \, dy = \int x \, dx", r"\int y \, dy = \int -x \, dx", r"\int \frac{1}{y^2} \, dy = \int 1 \, dx", r"\frac{1}{y} \, dy = x \, dx"},
    82: {r"\frac{K}{P(K - P)} \, dP = r \, dt", r"P = \frac{500}{1 + 9e^{-0.4t}}"},
    83: {r"P' = P\left(1 - \frac{P}{10}\right) - h"},
    84: {"(x y)' = x y' + y", "y' + p(x) \\, y = q(x)", "(e^x y)' = x e^x", "(e^{x^2} y)' = 4x e^{x^2}"},
    85: {r"\left((100 + t)^2 Q\right)' = 60(100 + t)^2", "L I' + R I = V"},
    86: {r"v = \frac{y}{x}", "y = x v", r"\int \frac{1}{v^2} \, dv = \int \frac{1}{x} \, dx"},
    88: {r"r = -1 \pm 2i"},
    90: {r"y'' + 4y = \cos(w x)"},
}


def plain(tex: str) -> str:
    tex = tex.replace(r"\left\vert", "|").replace(r"\right\vert", "|").replace(r"\omega", " {o} ").replace("dfrac", "frac")
    return re.sub(r"[.,]$", "", tex.strip().rstrip())


def said_in(lesson: int) -> str:
    return text_of(lesson)


def at(tex: str, world: dict):
    return value(plain(tex), {**world, "o": world.get("omega", 1.7)})


def split(tex: str) -> list[str]:
    """The sides of a line."""
    return re.split(r"=|\\approx", tex)


def shapes(tex: str) -> list[dict]:
    """Numbers for the constants of a solution and for the letters it's allowed to have."""
    fixed = {"k": 0.3, "a": 1.5, "r": 0.4, "K": 6.0, "omega": 1.7, "o": 1.7}
    if "A" in letters(plain(tex)):
        return [{**fixed, "A": a, "B": b} for a, b in ((1, 0), (0, 1), (1.2, -0.7))]
    return [{**fixed, "C": c, "y0": c} for c in (1.3, 2.1, 0.6)] if letters(plain(tex)) & {"C", "y0"} else [fixed]


def is_solved(equation: str, starts: str, solution: str) -> None:
    letter, tex = (p.strip() for p in solution.split("=", 1))
    names = letters(plain(f"{solution} + {equation}").replace("=", "+"))
    other = "t" if "t" in names and "x" not in names else "x"
    left, right = equation.split("=")
    first = value(re.search(r"\((.*?)\)", starts)[1]) if starts else 0
    for world in shapes(tex):
        there = {k: v for k, v in world.items() if k != letter}
        for x in (first + 0.07, first + 0.19, first + 0.28):
            here = {**there, **along(letter, lambda v: at(tex, {**there, other: v}), x, other)}
            a, b = at(left, here), at(right, here)
            assert abs(a - b) <= 1e-5 * max(1, abs(a), abs(b), abs(here[letter + "''"])), f"{solution} doesn't solve {equation}: {a} and {b} at {x}"
    for start in filter(None, starts.split(", ")):
        order, place, number = re.fullmatch(r"\w('*)\((.*?)\) = (.*)", start).groups()
        found = along(letter, lambda v: at(tex, {other: v}), value(place), other)[letter + order]
        assert is_near(found, at(number, {}), 1e-6), f"{solution} starts with {start}? It's {found}"


@pytest.mark.parametrize("lesson", UNIT)
def test_every_solution_solves_its_equation(lesson):
    text = said_in(lesson)
    for equation, starts, solution in SOLVED.get(lesson, ()):
        assert all(t in text for t in (equation, *filter(None, starts.split(", ")), solution)), (lesson, equation, solution)
        is_solved(equation, starts, solution)
    for equation, line in BETWEEN.get(lesson, ()):
        assert equation in text and line in text, (lesson, equation, line)
        stays_the_same(equation, line)


def stays_the_same(equation: str, line: str) -> None:
    letter = equation.split("'")[0].strip()[-1]
    other = "t" if letter in "QP" else "x"
    left, right = line.split("=")

    def gap(x, y):
        world = {"r": 0.4, "K": 6.0, "C": 0, other: x, letter: y}
        return at(left, world) - at(right, world)
    x, y, h = 0.7, 1.1, 1e-5
    world = {"r": 0.4, "K": 6.0, other: x, letter: y}
    a, b = equation.split("=")
    off, one = (at(a, {**world, letter + "'": s}) - at(b, {**world, letter + "'": s}) for s in (0, 1))
    slope = -off / (one - off)  # the equation is a line in y'
    moves = (gap(x + h, y + h * slope) - gap(x - h, y - h * slope)) / (2 * h)
    assert abs(moves) < 1e-5 * max(1, abs(gap(x, y))) and abs(gap(x, y + 0.1) - gap(x, y)) > 1e-3, f"{line} changes along a solution of {equation}"


def is_true(tex: str, world: dict) -> bool:
    signs = re.findall(r"=|\\approx", tex)
    sides = split(tex)
    sizes = [at(s, {**NUMBERS, **world}) for s in sides]
    return all(abs(a - b) <= (rounded(re.search(r"[\d.]+", side)[0]) if sign != "=" else 1e-6 * max(1, abs(a))) for (a, b), sign, side in zip(itertools.pairwise(sizes), signs, sides[1:]))


@pytest.mark.parametrize("lesson", UNIT)
def test_every_other_line_is_true(lesson):
    text = said_in(lesson)
    for tex, world in TRUE.get(lesson, ()):
        assert tex in text, (lesson, tex)
        assert is_true(tex, world), f"CA{lesson}: {tex}"


@pytest.mark.parametrize("lesson", UNIT)
def test_no_formula_is_left_out(lesson):
    known = {t for row in SOLVED.get(lesson, ()) for t in (row[0], row[2])} | {t for row in BETWEEN.get(lesson, ()) for t in row} | {t for t, _ in TRUE.get(lesson, ())} | SAYS.get(lesson, set())
    there = {t.strip() for m in re.finditer(BLOCK.pattern, text_of(lesson), flags=re.S | re.M) for t in m[1].split(r"\qquad") if "=" in t}
    assert there <= known, there - known
    assert all(t in text_of(lesson) for t in SAYS.get(lesson, ()))


# --- tables and text ------------------------------------------------------------

def steps(f, x: float, y: float, end: float, n: int) -> float:
    """Euler's method."""
    h = (end - x) / n
    for _ in range(n):
        x, y = x + h, y + h * f(x, y)
    return y


def test_the_tables_are_right():
    x, y = 0.0, 1.0
    rows = table_of(text_of(78), "| x | y | Slope x + y | Step up |")
    for at_x, at_y, *more in rows:
        assert (float(at_x), float(at_y)) == (x, y)
        assert not more or [float(m) for m in more] == [x + y, 0.25 * (x + y)]
        x, y = x + 0.25, y + 0.25 * (x + y)
    assert len(rows) == 5
    right = 2 * math.e - 2
    for n, number, error in table_of(text_of(78), "| Steps | Value | Error |"):
        found = steps(lambda x, y: x + y, 0, 1, 1, int(n))
        assert abs(found - float(number)) <= 5.1e-4 and abs(right - found - float(error)) <= 5.1e-4, n
    for (_, sign, word), y in zip(table_of(text_of(83), "| y | y' | So y |"), (-1, 1, 4), strict=True):
        assert (sign, word) == (("positive", "climbs") if y * (3 - y) > 0 else ("negative", "falls"))
    for under, _, _ in table_of(text_of(88), "| Under the root | Zeros | What the door does |"):
        assert under in ("negative", "0", "positive")
    for right_side, guess in table_of(text_of(89), "| Right side | Try |"):
        # With the right numbers, the guess fits, and the tool finds a solution of the same kind.
        found = run(f"dsolve(y'' + y' + y = {right_side.replace(chr(92) + 'sin', 'sin').replace('{', '(').replace('}', ')')}, y(0) = 0, y'(0) = 0)")
        assert found.text and letters(plain(guess)) - {"x"} <= {"K", "L", "M"}


def test_what_the_text_says_in_words():
    assert abs(500 / (1 + 9 * math.exp(-2)) - 225) < 1
    assert 20 * 200 - 2e7 / 200 ** 2 == 3500
    assert round(1 / (4 - 1.9 ** 2), 2) == 2.56 and is_near(1 / (4 - 1), 1 / 3)
    assert math.exp(-5) < 0.01  # after one second, the current is there
    for line, said in [("rests(y' = y*(1 - y/10) - 1.6)", "2 is unstable, 8 is stable"), ("rests(y' = y*(3 - y))", "0 is unstable, 3 is stable")]:
        assert all(part.split(" is ")[0] in run(line).text for part in said.split(", ")), run(line).text
    # The four orders of Runge and Kutta: ten times the steps, ten thousand times less error.
    def clever(n):
        x, y, h = 0.0, 1.0, 1 / n
        for _ in range(n):
            a = x + y
            b = x + h / 2 + y + h / 2 * a
            c = x + h / 2 + y + h / 2 * b
            y += h / 6 * (a + 2 * b + 2 * c + x + h + y + h * c)
            x += h
        return abs(y - 2 * math.e + 2)
    assert 8000 < clever(4) / clever(40) < 12000
    # One side of (-4K + 2L) cos(2x) + (-4L - 2K) sin(2x) from the text.
    k, m = -2, 1
    is_solved("v' = 1 + v^2", "", r"v = \tan(x + C)")
    for x in (0.3, 1.1):
        y = along("y", lambda v: k * math.cos(2 * v) + m * math.sin(2 * v), x, "x")
        assert is_near(y["y''"] + y["y'"], at(r"(-4K + 2L) \cos(2x) + (-4L - 2K) \sin(2x)", {"K": k, "L": m, "x": x}), 1e-6) and is_near(y["y''"] + y["y'"], 10 * math.cos(2 * x), 1e-6)
    # With friction, the swings stay at 2.5, and at 5 with half the friction.
    for friction, high in ((0.2, 2.5), (0.1, 5)):
        y = along("y", lambda v, high=high: high * math.sin(2 * v), 0.4, "x")
        assert is_near(y["y''"] + friction * y["y'"] + 4 * y["y"], math.cos(0.8), 1e-6)


# --- practice -------------------------------------------------------------------

#: Problems that aren't "solve this equation": what a program gets, or the words the answer starts with and whether that's so.
OTHER = {
    "76.7": -4, "76.8": 2, "76.9": ("$`y' = 2y`$", True),
    "77.1": 5 - 2, "77.2": 2 * -3, "77.3": 1 + 4, "77.4": ("On the line $`y = -x`$", 0.7 + -0.7 == 0), "77.5": ("On the line $`y = 1 - x`$", 0.7 + (1 - 0.7) == 1), "77.7": ("At $`y = 2`$ and $`y = -2`$", 2 ** 2 - 4 == 0 == (-2) ** 2 - 4),
    "77.8": ("The ones next to each other", True),
    "78.1": steps(lambda x, y: y, 0, 1, 1, 2), "78.2": steps(lambda x, y: 2 * x, 0, 0, 3, 3), "78.3": steps(lambda x, y: x - y, 0, 2, 0.5, 1), "78.4": steps(lambda x, y: x * y, 1, 2, 2, 2), "78.5": steps(lambda x, y: -2 * y, 0, 1, 2, 2),
    "78.6": steps(lambda x, y: y, 0, 1, 1, 7), "78.7": 0.04 / 4, "78.8": ("Too high", steps(lambda x, y: -x, 0, 0, 1, 4) > -0.5),
    "80.3": math.log(2) / 0.02, "80.4": math.log(2) / 8, "80.5": 6 * math.log(2) / math.log(4), "80.6": 0.5 ** 3, "80.7": 10 * math.sqrt(90 / 10), "80.8": 4 * math.log2(16), "80.9": 100 * 0.5 ** (10 / 5),
    "81.5": 10 / 0.2, "81.6": 20 + 80 * (40 / 80) ** 2, "81.7": 3 * math.log(2),
    "82.1": 800, "82.2": 400, "82.5": math.log((1 - 0.2) / 0.2) / 0.5, "82.6": ("It shrinks, down to 10", 15 * (1 - 1.5) < 0), "82.7": 0.6 / 0.002, "82.8": (1000 - 10) / 10,
    "83.6": ("None", True), "83.7": ("To 3", 100 * (3 - 100) < 0), "83.8": 10 * (1 - 10 / 20),
    "85.1": (r"$`Q' = 20 - \dfrac{Q}{25}`$", (2 * 10, 50 / 2) == (20, 25)), "85.2": 10 * 50, "85.5": 20 * math.log(2), "85.7": 100 / 0.05, "85.8": 6 / 0.3,
    "86.1": (r"$`v = \dfrac{y}{x}`$", True), "86.2": ("$`v = y^{-3}`$", 1 - 4 == -3),
    "88.6": 2 * math.pi / 5, "88.7": math.sqrt(4 * 9), "88.8": ("It creeps", 5 ** 2 - 4 * 4 > 0),
    "90.1": math.sqrt(49), "90.2": 1 / (4 - 9), "90.3": 9 / (25 - 16), "90.4": ("Yes", math.sqrt(16) == 4), "90.7": 1 / (0.5 * 3),
    "91.1": ("Sort the letters", True), "91.10": steps(lambda x, y: x + y * y, 0, 1, 1, 2),
}
#: The integrating factor m of y' + p y: its slope is m p.
FACTORS = {"84.1": lambda x: 3, "84.2": lambda x: 4 / x, "91.2": lambda x: x}
#: The right side of y' = f(y).
RESTS = {"83.1": lambda y: 5 - y, "83.2": lambda y: y * (y - 2), "83.3": lambda y: y * y - 9, "83.4": lambda y: y - y ** 3, "83.5": lambda y: y * (1 - y / 10) - 0.9, "91.9": lambda y: (y - 1) * (4 - y)}
#: Equations that the problem only describes.
STORIES = {"81.8": ("T' = -0.1(T - 25)", "T(0) = 5"), "85.3": (r"Q' = 20 - \frac{Q}{25}", "Q(0) = 0"), "85.4": (r"Q' = -\frac{Q}{20}", "Q(0) = 1000")}
#: One solution is asked for, not all of them.
ONE = {"77.6", "79.9", "89.1", "89.2", "89.3", "89.4", "91.8"}


def check_practice(key: str, problem: str, answer: str) -> None:
    asked, said = INLINE.findall(problem), INLINE.findall(answer)
    if m := re.match(r"Does \$`(.*?)`\$ solve \$`(.*?)`\$", problem):
        try:
            is_solved(m[2], "", m[1])
            solves = True
        except AssertionError:
            solves = False
        assert answer.startswith("Yes" if solves else "No"), key
    elif key in FACTORS:
        m = along("m", lambda v: at(re.sub(r"^m =", "", said[0]), {"x": v}), 0.7, "x")
        assert is_near(m["m'"], m["m"] * FACTORS[key](0.7), 1e-6), key
    elif key in RESTS:
        f, places = RESTS[key], re.findall(r"\$`[yP] = (-?\d+)`\$, (un)?stable", answer)
        assert [int(p) for p, _ in places] == [y for y in range(-20, 21) if abs(f(y)) < 1e-12], key
        assert all((f(int(p) - 0.01) > 0 > f(int(p) + 0.01)) != bool(un) for p, un in places), key
    elif key == "87.9":
        is_solved(said[0], "", "y = A e^x + B e^{4x}")
    elif key in OTHER:
        there = OTHER[key]
        if isinstance(there, tuple):
            assert there[1] and answer.startswith(there[0]), key
            return
        found = re.match(r"(?:To |At |About |\$`)*([^`]*?)(?:`\$|,| hours| years| tons| mg|°C|\.(?:\s|$)|$| grams| dollars)", answer)[1]
        found = at(split(found)[1 if re.match(r"[A-Za-z] =", found) else 0], {"n": 7})
        assert is_near(found, there, 1e-9), f"{key}: it's {there}, not {found}"
    else:
        equation, starts = STORIES.get(key) or (next(t for t in asked if "'" in t and not re.match(r"\w'*\(", t)), ", ".join(t for t in asked if re.match(r"\w'*\(\d\) =", t)))
        is_solved(plain(equation), starts, said[0])
        constants = letters(plain(said[0].split("=")[1])) & {"A", "B", "C"}
        wanted = set() if starts or key in ONE else {"A", "B"} if "''" in equation else {"C"}
        assert constants == wanted, f"{key}: {constants} instead of {wanted}"
        if wanted == {"A", "B"}:  # every height and every slope can be reached
            one, two = (along("y", lambda v, w=w: at(said[0].split("=")[1], {**w, "x": v}) - at(said[0].split("=")[1], {"A": 0, "B": 0, "x": v}), 0.2, "x") for w in ({"A": 1, "B": 0}, {"A": 0, "B": 1}))
            assert abs(one["y"] * two["y'"] - one["y'"] * two["y"]) > 1e-3, key


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    problems, answers = practice(path)
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number in problems:
        check_practice(f"{number_of(path)}.{number}", problems[number], answers[number])


def test_every_line_is_used():
    there = {f"{number_of(p)}.{n}" for p in LESSONS for n in practice(p)[0]}
    assert {*OTHER, *FACTORS, *RESTS, *STORIES, *ONE} <= there


def test_the_checks_can_fail():
    for key, problem, answer in [("79.1", "$`y' = 3x^2 y`$", "$`y = C e^{x^2}`$"), ("87.3", "$`y'' + 6y' + 9y = 0`$", "$`y = A e^{-3x} + B e^{-3x}`$"), ("87.1", "$`y'' - 5y' + 6y = 0`$", "$`y = C e^{3x}`$"), ("83.2", "", "$`y = 0`$, unstable, and $`y = 2`$, stable"),
                                 ("81.3", "Solve $`y' = 6 - 2y`$ with $`y(0) = 0`$.", "$`y = 3 - 2e^{-2t}`$"), ("76.3", "Does $`y = e^{-x}`$ solve $`y' = y`$?", "Yes."), ("84.1", "", "$`e^{2x}`$"), ("78.4", "", "$`5.5`$"), ("85.2", "", "At 400 grams.")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    with pytest.raises(AssertionError):
        stays_the_same("y' = x y", r"\ln\left\vert y\right\vert = x^2 + C")
    assert not is_true(r"2e - 2 \approx 3.45", {})
