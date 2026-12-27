r"""The lessons about more ways to integrate, and what integrals are for, are right: every formula, table and answer is worked out again.

An integral with limits is added up with plain numbers, also up to infinity and next to a wall. For one without, both sides of the equation
are turned into slopes, with the letters u and w standing for what the lesson says.
"""
import itertools
import math
import re

import pytest

from sparkquill.errors import MathError
from sparkquill.mathkit import run

from .test_curve_lessons import rounded, table_of
from .test_derivative_lessons import near_slope, number_of, practice, text_of
from .test_integral_lessons import BRACKET, INTEGRAL, equations
from .test_math_lessons import CALCULUS, INLINE
from .texmath import is_near, letters, value

UNIT = range(44, 60)
LESSONS = [p for p in CALCULUS if number_of(p) in UNIT]
PLACES = (0.31, 0.62, 0.87)
TERM = re.compile(rf"([+-]?)\s*(\\frac\{{\d+\}}\{{\d+\}}|\d+|n)?\s*{INTEGRAL.pattern}")
STANDS_FOR = {  # what u and w are, for the equations with this in them
    (46, "u"): math.cos, (47, "4\\cos^2 w"): lambda x: math.asin(x / 2), (47, "4\\sin^2 w"): lambda x: math.atan(x / 2), (48, "u"): math.sin,
    (49, "u e^u"): math.sqrt, (49, "u^2 - 1"): math.exp,
}
#: Rules about all functions, definitions, and what a lesson puts in. The numbers behind them are checked by ``run`` below.
SAYS = {
    44: {"(f \\cdot g)' = f' g + f g'", "\\int f \\cdot g' \\, dx = f \\cdot g - \\int f' \\cdot g \\, dx"},
    47: {r"\sqrt{4 - x^2} = 2\cos w", r"\sin w = \frac{x}{2}", r"\cos w = \frac{\sqrt{4 - x^2}}{2}", r"\sin w = \frac{x}{\sqrt{x^2 + 4}}", r"\frac{x^2}{a^2} + \frac{y^2}{b^2} = 1"},
    48: {"1 = A(x + 1) + B(x - 1)", r"\frac{x}{(x - 1)^2} = \frac{A}{x - 1} + \frac{B}{(x - 1)^2}"},
    53: {r"V = \int_a^b A(x) \, dx", r"V = \int_a^b \pi \left(f(x)\right)^2 \, dx"},
    54: {r"V = \int_a^b \pi \left(\text{outer}^2 - \text{inner}^2\right) dx", r"V = \int_a^b 2\pi x \cdot f(x) \, dx"},
    55: {r"\sqrt{(dx)^2 + (dy)^2} = \sqrt{1 + \left(\frac{dy}{dx}\right)^2} \, dx", r"L = \int_a^b \sqrt{1 + \left(f'(x)\right)^2} \, dx", r"L = \int_a^b \sqrt{\left(x'(t)\right)^2 + \left(y'(t)\right)^2} \, dt",
         r"S = \int_a^b 2\pi f(x) \sqrt{1 + \left(f'(x)\right)^2} \, dx"},
    56: {r"W = \int_a^b F(x) \, dx"},
    57: {r"\bar{x} = \frac{m_1 x_1 + m_2 x_2}{m_1 + m_2}", r"\bar{x} = \frac{1}{A} \int_a^b x \cdot \left(f(x) - g(x)\right) dx", r"\bar{y} = \frac{1}{A} \int_a^b \frac{\left(f(x)\right)^2 - \left(g(x)\right)^2}{2} \, dx"},
    58: {r"A = \int_{\alpha}^{\beta} \frac{r^2}{2} \, d\theta", r"L = \int_{\alpha}^{\beta} \sqrt{r^2 + (r')^2} \, d\theta", "r^2 + (r')^2 = 2 + 2\\cos\\theta", "A = \\int_a^b y(t) \\cdot x'(t) \\, dt"},
}
#: "u = x^2 + 1" and "k = 100" only give something a name.
NAMES = re.compile(r"([fguwyrxtABThSkRI]'?|d[xuw]|\\theta|[fF]\(x\))$")
#: How each practice problem is solved. "int" is the integral in the problem, "none" one that diverges, "word" compares the start of the answer.
LINES = {
    "44.1": "int", "44.2": "int", "44.3": "int", "44.4": "int", "44.5": "int", "44.6": "int", "44.7": "int", "44.8": "int",
    "44.9": "word: byparts(x^3*ln(x), ln(x)) -> x^4*ln(x)/4 - x^4/16 + C -> The logarithm.",
    "45.1": "int", "45.2": "int", "45.3": "int", "45.4": "int", "45.5": "int", "45.6": "int", "45.7": "int", "45.8": "int", "45.9": "5",
    "46.1": "int", "46.2": "int", "46.3": "int", "46.4": "int", "46.5": "int", "46.6": "int", "46.7": "int", "46.8": "int", "46.9": "int",
    "47.1": "int", "47.2": "int", "47.3": "int", "47.4": "int", "47.5": "int", "47.6": "int", "47.7": "4/cos(w)", "47.8": "integrate(4*3/5*sqrt(25 - x^2), 0, 5)",
    "48.1": "int", "48.2": "int", "48.3": "int", "48.4": "int", "48.5": "int", "48.6": "int", "48.7": "int", "48.8": "int",
    "49.1": "int", "49.2": "int", "49.3": "int", "49.4": "int", "49.5": "int", "49.6": "int", "49.7": "int", "49.8": "int", "49.9": "int",
    "49.10": "word: integrate(x*cos(x^2)) -> sin(x^2)/2 + C -> The first one.",
    "50.1": "trapezoid(x^2, 0, 4, 4)", "50.2": "simpson(x^2, 0, 4, 4)", "50.3": "trapezoid(1/x, 1, 3, 2)", "50.4": "simpson(1/x, 1, 3, 2)", "50.5": "simpson(x^3, 0, 2, 2)",
    "50.6": "5*(0 + 2*6 + 2*10 + 12)/2", "50.7": "word: trapezoid(x^2, 0, 1, 2) - 1/3 > 0 -> true -> Too much.", "50.8": "0.08/4",
    "51.1": "int", "51.2": "int", "51.3": "none", "51.4": "int", "51.5": "int", "51.6": "int", "51.7": "int", "51.8": "integrate(1/(x*ln(x)^2), e, inf)", "51.9": "integrate(12e^(-t/5), 0, inf)",
    "52.1": "int", "52.2": "none", "52.3": "int", "52.4": "int", "52.5": "int", "52.6": "none", "52.7": "none", "52.8": "int",
    "53.1": "volume(x^2, 0, 1)", "53.2": "volume(2x, 0, 3)", "53.3": "volume(sqrt(sin(x)), 0, pi)", "53.4": "volume(e^x, 0, 1)", "53.5": "volume(1/x, 1, 4)",
    "53.6": "volume(sqrt(9 - x^2), -3, 3)", "53.7": "integrate((4 - x)^2, 0, 4)", "53.8": "volume(sqrt(25 - x^2), 3, 5)",
    "54.1": "volume(sqrt(x), x)", "54.2": "volume(4, x^2)", "54.3": "shells(x, x^2)", "54.4": "shells(sin(x), 0, pi)", "54.5": "shells(1/x, 1, 3)", "54.6": "shells(e^(-x^2), 0, 1)",
    "54.7": "volume(x^2 + 1, 1, 0, 1)", "54.8": "shells(2sqrt(25 - x^2), 3, 5)",
    "55.1": "arclength(2x + 1, 0, 3)", "55.2": "arclength(2x^(3/2)/3, 0, 3)", "55.3": "arclength(ln(cos(x)), 0, pi/4)", "55.4": "arclength(3cos(t), 3sin(t), 0, pi)",
    "55.5": "arclength(t^2, t^3, 0, 1)", "55.6": "arclength(x^3/6 + 1/(2x), 1, 2)", "55.7": "surface(x, 0, 1)", "55.8": "surface(x^3, 0, 1)",
    "56.1": "integrate(50x, 0, 0.4)", "56.2": "integrate(50x, 0.4, 0.8)", "56.3": "integrate(6x^2, 1, 3)", "56.4": "integrate(20x, 0, 10)", "56.5": "integrate(20x, 0, 10) + 5*10*10",
    "56.6": "integrate(20(10 - x), 0, 5)", "56.7": "integrate(10000*2*3*x, 0, 2)", "56.8": "integrate(100/x^2, 5, inf)",
    "57.1": "(2*1 + 6*5)/(2 + 6)", "57.2": "integrate(x*x, 0, 6)/integrate(x, 0, 6)", "57.3": "centroid(x, 0, 3)", "57.4": "centroid(sqrt(x), 0, 4)", "57.5": "centroid(x, x^2)",
    "57.6": "centroid(sqrt(4 - x^2), 0)", "57.7": "centroid(sin(x), 0, pi)", "57.8": "volume(3 + sqrt(1 - x^2), 3 - sqrt(1 - x^2), -1, 1)",
    "58.1": "polararea(t, 0, pi)", "58.2": "polararea(2cos(t), -pi/2, pi/2)", "58.3": "polararea(cos(2t), -pi/4, pi/4)", "58.4": "polararea(2 + cos(t), 0, 2pi)",
    "58.5": "polararea(e^(t/2), 0, 1)", "58.6": "polararea(3, 0, pi/2) - polararea(2, 0, pi/2)", "58.7": "arclength(e^t*cos(t), e^t*sin(t), 0, 1)",
    "58.8": "integrate(3sin(t)*4sin(t), 0, 2pi)",
    "59.1": "int", "59.2": "int", "59.3": "int", "59.4": "int", "59.5": "int", "59.6": "int", "59.7": "volume(1/sqrt(x^2 + 1), 0, 1)", "59.8": "shells(x^3, 0, 1)",
    "59.9": "arclength((x^2 + 2)^(3/2)/3, 0, 3)", "59.10": "integrate(300x, 0, 0.2)", "59.11": "centroid(6 - 2x, 0, 3)",
}


def add_up(f, low: float, high: float) -> float:
    """An integral from many values that crowd at both ends, so that a wall or an endless tail does no harm."""
    if low > high:
        return -add_up(f, high, low)
    if low < 0 < high:  # there may be a gap
        return add_up(f, low, 0) + add_up(f, 0, high)
    if math.isinf(low):
        return add_up(lambda x: f(-x), -high, math.inf)
    total, step = 0.0, 1 / 64
    for k in range(-384, 385):
        s = k * step
        grow, speed = math.exp(math.pi * math.sinh(s)), math.pi * math.cosh(s)
        if math.isinf(high):  # x = low + grow
            x, weight = low + grow, grow * speed
        else:
            share = grow / (1 + grow)
            x, weight = low + (high - low) * share, (high - low) * share / (1 + grow) * speed
        try:
            total += f(x) * weight * step if low < x < high else 0
        except (ValueError, ZeroDivisionError, OverflowError):
            continue  # so close to the end that a computer can't tell the difference
    return total


def plain(tex: str) -> str:
    return tex.replace(r"d\theta", "dt").replace(r"\theta", " t ").replace(r"\left\vert", "|").replace(r"\right\vert", "|").replace(r"\infty", "10^{400}").strip()


def end(tex: str, world: dict) -> float:
    if "10^{400}" in tex:
        return -math.inf if tex.strip().startswith("-") else math.inf
    return value(tex, world)


def size(tex: str, world: dict | None = None) -> float:
    """The value of one side: integrals with limits and square brackets are worked out first."""
    tex, world = plain(tex), world or {}
    if m := INTEGRAL.search(tex):
        low, high = (end(a or b, world) for a, b in ((m[1], m[2]), (m[3], m[4])))
        there = add_up(lambda v: value(m[5].strip() or "1", {**world, m[6]: v}), low, high)
        return size(f"{tex[:m.start()]} ({there:.12f}) {tex[m.end():]}", world)
    if m := BRACKET.search(tex):
        letter = next(v for v in (*"xt", *letters(m[1])) if v in letters(m[1]))
        low, high = (min(max(end(a or b, world), -1e9), 1e9) for a, b in ((m[2], m[3]), (m[4], m[5])))

        def at(v: float) -> float:
            try:
                return value(m[1], {**world, letter: v})
            except ValueError:  # ln(x) at 0
                return value(m[1], {**world, letter: v + 1e-12})
        return size(f"{tex[:m.start()]} ({at(high) - at(low):.12f}) {tex[m.end():]}", world)
    return value(tex, world)


def slope(tex: str, x: float, stands_for: dict) -> float:
    """The slope of a family of functions, written with integral signs, with ``+ C`` or with both."""
    tex = re.sub(r"\+ C$", "", plain(tex).strip())

    def at(v: float) -> dict:
        return {"n": 3, "x": v, "t": v, **{name: f(v) for name, f in stands_for.items()}}
    total = 0.0
    for m in TERM.finditer(tex):
        front = value(m[2], at(x)) if m[2] else 1
        body, letter = m[7], m[8]
        across = near_slope(stands_for[letter], x) if letter in stands_for else 1
        total += (-1 if m[1] == "-" else 1) * front * value(body.strip() or "1", at(x)) * across
    rest = TERM.sub("", tex).strip()
    return total + (near_slope(lambda v: value(rest, at(v)), x) if rest else 0)


def check_equation(tex: str, lesson: int) -> bool:
    """Checks one equation, and says whether there was something to check."""
    tex = tex.strip().rstrip(",")
    if tex in SAYS.get(lesson, ()) or NAMES.match(tex.split("=")[0].strip()) and r"\int" not in tex and "approx" not in tex or tex.endswith(r"= \infty"):
        return False
    signs = re.findall(r"=|\\approx", tex)
    parts = [p.strip() for p in re.split(r"=|\\approx", tex)]
    stay = [i for i, p in enumerate(parts) if r"\lim" not in p and p != r"\infty"]
    if re.search(r"\\int(?!_)|\+ C$", tex):
        stands_for = {name: f for (n, mark), f in STANDS_FOR.items() if n == lesson and mark in tex for name in (mark if mark in "uw" else "w" if " w" in mark else "u")}
        for x in PLACES:
            sizes = [slope(parts[i], x, stands_for) for i in stay]
            assert all(is_near(a, b, 1e-5) for a, b in itertools.pairwise(sizes)), f"CA{lesson}: {tex} {sizes}"
        return True
    first = parts[0]
    if re.fullmatch(r"[AVLSWT]|\\bar\{[xy]\}", first):
        stay = [i for i in stay if i]
    world = {"x": 0.83, "t": 0.83, "r": 1.7, "a": 0.4, "b": 2.6, "R": 6.4}
    sizes = {i: size(parts[i], world) for i in stay}
    for i, j in itertools.pairwise(stay):
        zeros = 10 ** (len(parts[j]) - len(parts[j].rstrip("0"))) if parts[j].isdigit() else 1  # 141000 is rounded, too
        room = rounded(parts[j]) * zeros if r"\approx" in signs[i:j] else 1e-6 * max(1, abs(sizes[j]))
        assert abs(sizes[i] - sizes[j]) <= room, f"CA{lesson}: {tex} {sizes}"
    return len(stay) > 1


@pytest.mark.parametrize("lesson", UNIT)
def test_every_equation_is_true(lesson):
    assert sum(check_equation(t, lesson) for t in equations(lesson)) >= (1 if lesson == 59 else 2)


# --- tables and text ------------------------------------------------------------

def test_the_tables_are_right():
    world = {"a": 3.0, "w": 0.7}
    for under, put, becomes in table_of(text_of(47), "| Under the root | Put in | The root becomes |"):
        assert is_near(math.sqrt(value(under, {"a": 3.0, "x": value(put.split("=")[1], world)})), value(becomes, world)), under
    for piece, anti in table_of(text_of(48), "| Piece | Antiderivative |"):
        assert all(is_near(value(piece, {"x": x}), near_slope(lambda v: value(plain(anti), {"x": v}), x), 1e-5) for x in PLACES), piece
    down = [(value(sign + "1") if sign == "-" else 1.0, left, right) for sign, left, right in table_of(text_of(45), "| Sign | Derivatives | Antiderivatives |")[:4]]
    assert len(down) == 4
    for (one, left, right), (two, after, below) in itertools.pairwise(down):
        for x in PLACES:
            assert one == -two and is_near(value(after, {"x": x}), near_slope(lambda v: value(left, {"x": v}), x), 1e-5) and is_near(value(right, {"x": x}), near_slope(lambda v: value(below, {"x": v}), x), 1e-5)
    for strips, slanted, bent in table_of(text_of(50), "| Strips | Trapezoids | Simpson |"):
        for tool, said in (("trapezoid", slanted), ("simpson", bent)):
            assert abs(value(run(f"{tool}(1/x, 1, 2, {strips}) + 0.0").tex) - float(said)) <= rounded(said), (tool, strips)


def test_what_the_text_says_in_words():
    for line, said in [("integrate(x^2, 0, 2) + integrate(sqrt(y), y, 0, 4)", "8"), ("apart(1/(x^2 - 1))", "1/(2(x - 1)) - 1/(2(x + 1))"), ("integrate(pi*(6/6*4x/6)^2, 0, 6)", "32pi"), ("integrate((4x/6)^2, 0, 6)", "32"), ("integrate(5e^(-t/4), 0, inf)", "20"),
                       ("integrate(1/x^4, 1, inf)", "1/3"), ("integrate(1/sqrt(x), 0, 1)", "2"), ("limit(x*ln(x), x, 0, right)", "0"), ("volume(sqrt(x), 0, 4)", "8pi"), ("volume(x, x^2)", "2pi/15"), ("shells(x^2, 0, 2)", "8pi"),
                       ("arclength(cosh(x), -1, 1)", "2sinh(1)"), ("arclength(t - sin(t), 1 - cos(t), 0, 2pi)", "8"), ("(3*1 + 5*9)/(3 + 5)", "6"), ("centroid(x^2, 0, 2)", "(3/2, 6/5)"), ("centroid(4 - x^2, 0)", "(0, 8/5)"), ("centroid(3 - x, 0, 0, 3)", "(1, 1)"),
                       ("polararea(1 + cos(t), 0, 2pi)", "3pi/2"), ("polararea(2cos(t), 0, 2pi)", "2pi"), ("polararea(sin(2t), 0, pi/2)", "pi/8"), ("arclength((1 + cos(t))*cos(t), (1 + cos(t))*sin(t), 0, 2pi)", "8"), ("integrate(100x, 0.2, 0.4)", "6"),
                       ("volume(3 + sqrt(1 - x^2), 3 - sqrt(1 - x^2), -1, 1)", "6pi^2"), ("integrate(4*3/5*sqrt(25 - x^2), 0, 5)", "15pi")]:
        assert run(line).text == said, f"{line}: {run(line).text}"
    for line, said in [("arclength(sin(x), 0, pi)", 3.82), ("trapezoid(e^(-x^2), 0, 1, 4)", 0.7430), ("simpson(e^(-x^2), 0, 1, 4)", 0.7469), ("nint(e^(-x^2), 0, 1)", 0.7468), ("sqrt(2*10*6400000)/1000 + 0.0", 11.3), ("(4*3 + 1)*0 + sqrt(80)", 8.944)]:
        assert abs(value(run(line).tex) - said) < 0.02, line
    for x in range(5):
        assert abs(math.exp(-(x / 4) ** 2) - (1, 0.9394, 0.7788, 0.5698, 0.3679)[x]) < 5e-5
    for line in ("integrate(1/x, 1, inf)", "integrate(1/x, 0, 1)", "integrate(1/x^2, -1, 1)", "integrate(1/x, -1, 1)", "integrate(1/(x - 2), 0, 3)", "integrate(e^(-x^2))", "integrate(sin(x)/x)", "integrate(1/ln(x))", "integrate(sqrt(1 + x^3))", "integrate(cos(x^2))"):
        with pytest.raises(MathError):
            run(line)


# --- practice -------------------------------------------------------------------

def check_practice(key: str, problem: str, answer: str, line: str) -> None:
    said = INLINE.findall(answer)
    m = INTEGRAL.search(plain(INLINE.search(problem)[1])) if line in ("int", "none") else None
    if line == "none":
        assert "diverge" in answer, key
        with pytest.raises(MathError):
            run(f"integrate({to_line(m[5])}, {m[6]}, {to_line(m[1] or m[2])}, {to_line(m[3] or m[4])})")
    elif m and not (m[1] or m[2]):
        ours = plain(said[0])
        assert ours.endswith("+ C"), key
        for x in PLACES:
            assert is_near(slope(ours, x, {}), value(m[5], {m[6]: x}), 1e-5), f"{key}: the slope at {x} is {slope(ours, x, {})}"
    elif m:
        assert is_near(value(said[0]), size(m[0]), 1e-6), f"{key}: it's {size(m[0])}"
    elif line.startswith("word: "):
        tool, there, start = line.removeprefix("word: ").split(" -> ")
        assert run(tool).text == there and answer.startswith(start), f"{key}: {run(tool).text}"
    else:
        ours, theirs = (value(t.replace(r"\left(", "(").replace(r"\right)", ")"), {"w": 0.7}) for t in (said[0], run(line).tex))
        assert is_near(ours, theirs), f"{key}: it's {run(line).text}"


def to_line(tex: str) -> str:
    """A formula in a lesson as a line for the math tools."""
    tex = re.sub(r"\\d?frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", r"((\1)/(\2))", tex)
    tex = re.sub(r"\\(tan|ln) x", r"\1(x)", re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", tex))
    return tex.replace("10^{400}", "inf").replace(r"\pi", "pi").replace("{", "(").replace("}", ")").replace(r"\,", " ").strip()


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    problems, answers = practice(path)
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number in problems:
        key = f"{number_of(path)}.{number}"
        check_practice(key, problems[number], answers[number], LINES[key])


def test_every_line_is_used():
    assert LINES.keys() == {f"{number_of(p)}.{n}" for p in LESSONS for n in practice(p)[0]}
    for lesson, sayings in SAYS.items():
        there = {t.strip().rstrip(",") for t in equations(lesson)}
        assert set(sayings) <= there, (lesson, set(sayings) - there)


def test_the_checks_can_fail():
    for key, problem, answer in [("44.1", r"$`\int x \sin x \, dx`$", r"$`x \sin x - \cos x + C`$"), ("46.2", r"$`\int \sin^2 x \, dx`$", r"$`\dfrac{x}{2} + \dfrac{\sin(2x)}{4} + C`$"), ("51.4", r"$`\int_0^{\infty} x e^{-x} \, dx`$", "$`2`$"),
                                 ("52.4", r"$`\int_0^2 \dfrac{1}{\sqrt{2 - x}} \, dx`$", r"$`\sqrt{2}`$"), ("52.2", r"$`\int_0^1 \dfrac{1}{x^{3/2}} \, dx`$", "$`2`$"), ("57.4", "", r"$`\left(\dfrac{12}{5}, \dfrac{3}{5}\right)`$"), ("54.7", "", r"$`\dfrac{8\pi}{15}`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer, LINES[key])
    for tex, lesson in [(r"\int x e^x \, dx = x e^x - \int e^x \, dx = x e^x + e^x + C", 44), (r"\int_1^{\infty} \frac{1}{x^2} \, dx = 2", 51), (r"\int \sin^3 x \, dx = \int (1 + \cos^2 x) \sin x \, dx", 46), (r"V = \int_0^4 \pi \left(4 - y\right) dy = 16\pi - 8\pi = 9\pi", 54),
                        (r"\int \sqrt{4 - x^2} \, dx = \int 2\cos w + 4\cos^2 w \, dw = 2w + 2\sin w \cos w + C", 47)]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
