"""The lessons about derivatives are right: every formula, table and answer is worked out again.

``texmath`` works out the TeX without SparkQuill, and a derivative is checked with two values close to each other. So a letter such as ``u`` or
``y`` stands for a function of x here, and ``u'`` for its slope. The answers to the practice problems come from the math tools.
"""
import itertools
import math
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_math_lessons import ANSWERS, BLOCK, CALCULUS, INLINE, ITEM
from .test_matrix_lessons import split
from .test_trigonometry_lessons import plain
from .texmath import is_near, letters, value

LESSONS = [p for p in CALCULUS if int(p.name[:2]) <= 15]
STEP, ROOM = 1e-5, 1e-6
PLACES = (0.21, 0.35, 0.44)

ORDER = re.compile(r"^\s*\\frac\{d\}\{dx\}\s*(.+)$", re.S)
PRIMED = re.compile(r"^\s*(?:\\left)?(\(.+\)|f\(g\(x\)\))'\s*$", re.S)
SLOPE = re.compile(r"^\s*(?:(\w)('+)|(\w)('+)\((\w)\)|(\w)\^\{\((\d)\)\}\((\w)\)|\\frac\{d(\w)\}\{dx\})\s*$")
NAMED = re.compile(r"^\s*([a-z])(?:\(([a-z])\))?\s*$")


def rules(x: float) -> dict:
    """Functions of x for the letters in the rules."""
    inner = lambda t: t * t + 1  # noqa: E731
    return {"x": x, "u": math.sin(x) + 2, "u'": math.cos(x), "v": x ** 3 + 1, "v'": 3 * x * x, "w": math.exp(x), "w'": math.exp(x), "c": 1.7, "a": 2.3, "n": 2.6, "h": 0.2, "k": 0.4,
            "f": math.sin, "f'": math.cos, "g": inner, "g'": lambda t: 2 * t}


def curve(y, slope):
    return lambda x: {**rules(x), "y": y(x), "y'": slope(x)}


def folium(x: float) -> float:
    """The lowest y above 0 with x^3 + y^3 = 6xy."""
    low, high = 0.0, math.sqrt(2 * x)
    for _ in range(80):
        middle = (low + high) / 2
        low, high = (low, middle) if x ** 3 + middle ** 3 < 6 * x * middle else (middle, high)
    return low


def near_slope(f, x: float) -> float:
    return (f(x + STEP) - f(x - STEP)) / (2 * STEP)


#: The worlds in which the equations of a lesson can be true. Without an entry, it's only ``rules``.
WORLDS = {
    5: [rules, lambda x: {**rules(x), "q": rules(x)["u"] / rules(x)["v"], "q'": near_slope(lambda t: rules(t)["u"] / rules(t)["v"], x)}],
    11: [curve(lambda x: math.sqrt(25 - x * x), lambda x: -x / math.sqrt(25 - x * x)), curve(folium, lambda x: near_slope(folium, x)), rules],
    12: [curve(math.asin, lambda x: 1 / math.sqrt(1 - x * x)), rules],
    13: [curve(lambda x: x ** x, lambda x: x ** x * (math.log(x) + 1)), curve(lambda x: x * x * math.sqrt(x + 1) / (x + 3) ** 4, lambda x: near_slope(lambda t: t * t * math.sqrt(t + 1) / (t + 3) ** 4, x)),
         curve(lambda x: x ** 2.6, lambda x: 2.6 * x ** 1.6)],
}
#: Equations that aren't meant to be true for every x: places, points and the values there.
OTHERS = {
    0: {"f'(x) = 0"}, 1: {"n = 4"}, 2: {"y = x - 2", "f'(x) = 0", "y = (x - 1) - 1"}, 7: {r"\frac{dy}{dx} = \frac{dy}{du} \cdot \frac{du}{dx}"}, 10: {r"x \cdot (\ln x)' = 1", r"\log_a x = \frac{\ln x}{\ln a}"}, 12: {"y = x", r"\tan y = x"},
    14: {"v(t) = s'(t)", "a(t) = v'(t) = s''(t)", "f''(x) = -f(x)"},
}
#: How each practice problem is solved: "d" takes the derivative of the formula in the problem. "line:" is the equation of a line, "same:" an
#: answer with letters, "places:" all solutions, and "word:" starts the answer if the tool comes to the value behind the arrow.
LINES = {
    "0.1": "subs(diff(x^2), x = 5)", "0.2": "places: solve(2x = -8)", "0.3": "0", "0.4": "word: -2 < 0 -> true -> It falls", "0.5": "same: diff(5x - 2)", "0.6": "subs(diff(t^2), t = 6)", "0.7": "word: integrate(2t, 0, 3) -> 9 -> An area", "0.8": "3^2 + 2*3",
    **{f"1.{k}": "d" for k in (1, 2, 3)}, "1.4": "same: diff(t^8)", "1.5": "subs(diff(x^4), x = -1)", "1.6": "subs(diff(x^3), x = 5)", "1.7": "subs(diff(x^3), x = 10)", "1.8": "diff(3^2, x)",
    **{f"2.{k}": "d" for k in (1, 2, 3, 4)}, "2.5": "subs(diff(3x^2 - 5x), x = 2)", "2.6": "line: tangent(x^2 - 4x, 3)", "2.7": "places: solve(diff(x^2 - 10x + 7) = 0)", "2.8": "subs(diff(20t - 5t^2), t = 1)",
    **{f"3.{k}": "d" for k in (1, 2, 3, 4, 5, 6)}, "3.7": "subs(diff(sqrt(x)), x = 9)", "3.8": "subs(diff(12/x), x = 2)",
    "4.1": "3*2 + 4*5", **{f"4.{k}": "d" for k in (2, 3, 4, 5)}, "4.6": "3 + 2*4", "4.7": "subs(diff((50 + 2t)(20 + t)), t = 0)", "4.8": "subs(diff((x^2 - 1)(x + 4)), x = 1)",
    **{f"5.{k}": "d" for k in (1, 2, 3, 4, 5)}, "5.6": "(1*2 - 6*3)/2^2", "5.7": "subs(diff(x/(x^2 + 1)), x = 0)", "5.8": "places: solve(diff(x/(x^2 + 1)) = 0)",
    **{f"6.{k}": "d" for k in (1, 2, 3, 4, 5)}, "6.6": "subs(diff(sin(x)), x = pi)", "6.7": "subs(diff(tan(x)), x = pi/4)", "6.8": "line: tangent(sin(x), 0)",
    **{f"7.{k}": "d" for k in (1, 2, 3, 4, 5, 6)}, "7.7": "subs(diff((2x - 3)^5), x = 2)", "7.8": "2*400",
    **{f"8.{k}": "d" for k in (1, 2, 3, 4, 5, 6)}, "8.7": "subs(diff(x*sqrt(x + 5)), x = 4)", "8.8": "word: 1 + 1 -> 2 -> The product rule",
    **{f"9.{k}": "d" for k in (1, 2, 3, 4, 5, 6)}, "9.7": "subs(diff(e^(2x)), x = 0)", "9.8": "subs(diff(500e^(0.2t)), t = 0)",
    **{f"10.{k}": "d" for k in (1, 2, 3, 4, 5, 6)}, "10.7": "subs(diff(ln(x)), x = 1/4)", "10.8": "line: tangent(ln(x), 1)",
    "11.1": "implicit(x^2 + y^2 = 100, (6, 8))", "11.2": "same: implicit(y^2 = 4x)", "11.3": "same: implicit(x*y = 12)", "11.4": "implicit(x*y = 12, (3, 4))", "11.5": "implicit(x^2 + 4y^2 = 8, (2, 1))", "11.6": "word: diff(y^3) -> 3y^2 -> It's $`3y^2 \\cdot y'`$",
    "11.7": "line: tangent(x^2 + y^2 = 25, (-3, 4))", "11.8": "implicit(x^2 + x*y + y^2 = 7, (1, 2))",
    **{f"12.{k}": "d" for k in (1, 2, 3, 4, 5)}, "12.6": "subs(diff(atan(x)), x = 0)", "12.7": "subs(diff(asin(x)), x = 3/5)", "12.8": "1/5",
    "13.1": "same: diff(x^pi)", "13.2": "d", "13.3": "d", "13.4": "diff(5x)", "13.5": "subs(diff(ln(x^3*(x + 1)^2)), x = 1)", "13.6": "subs(diff(x^x), x = 1)", "13.7": "4/80*100", "13.8": "1/e",
    "14.1": "same: diff(x^5, x, 2)", "14.2": "same: diff(3x^2 - 8x + 1, x, 2)", "14.3": "same: diff(cos(x), x, 2)", "14.4": "same: diff(e^(2x), x, 3)", "14.5": "same: diff(ln(x), x, 2)", "14.6": "subs(diff(t^3, t, 2), t = 2)",
    "14.7": "word: subs(diff(x^4 - 6x^2, x, 2), x = 0) -> -12 -> Downward", "14.8": "same: diff(sin(x), x, 4)",
    **{f"15.{k}": "d" for k in range(1, 8)}, "15.8": "implicit(x^2 + y^2 = 13, (2, 3))", "15.9": "line: tangent(x*e^x, 0)", "15.10": "subs(diff(x^3 - 5x, x, 2), x = 2)",
}


def number_of(path) -> int:
    return int(path.name[:2])


def text_of(lesson: int) -> str:
    """The text before the practice problems, without graphs."""
    path = next(p for p in CALCULUS if number_of(p) == lesson)
    return re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M).split("## Practice")[0]


def side_at(tex: str, world, x: float) -> float:
    """The value of one side of an equation at x. An order to take the derivative is followed."""
    if m := ORDER.match(tex) or PRIMED.match(tex):
        return near_slope(lambda t: value(m[1], world(t)), x)
    return value(tex.replace(r"\frac{dy}{dx}", "y'").replace(r"\frac{dy}{du} \cdot \frac{du}{dx}", "y'"), world(x))


def is_true(tex: str, world, last: dict) -> bool:
    """Whether an equation holds everywhere. ``last`` has the function each name stands for, with its derivatives."""
    parts = [s.strip() for s in tex.replace("&", "").split("=") if s.strip()]
    if m := SLOPE.match(parts[0]):
        name, order = m[1] or m[3] or m[6] or m[9], len(m[2] or m[4] or "'") if not m[7] else int(m[7])
        letter = m[5] or m[8] or "x"
        if (name, order - 1) in last and not letters("+".join(parts[1:])) - {letter}:
            before, last[name, order] = last[name, order - 1], parts[-1]
            return all(is_near(near_slope(lambda t: value(before, {letter: t}), x), value(p, {letter: x}), 1e-5) for x in PLACES for p in parts[1:])
    try:
        return all(is_near(side_at(a, world, x), side_at(b, world, x), ROOM) for x in PLACES for a, b in itertools.pairwise(parts))
    except KeyError:  # a letter that has no value in this world
        return False


def check_equation(tex: str, lesson: int, last: dict) -> bool:
    """Checks one equation, and says whether there was something to check."""
    tex = tex.strip()
    parts = [s for s in tex.split("=") if s.strip()]
    if len(parts) < 2 or tex in OTHERS.get(lesson, ()) or re.search(r"\\(dots|ne|neq|le|to|lim|text|begin)(?![a-z])|[<>]|d\^2", tex):
        return False
    if re.fullmatch(r"[xt] = -?\d+", tex):  # a place
        return False
    if (m := NAMED.match(parts[0])) and (m[2] or m[1] in "yuv") and not letters(parts[1]) - {"x", "t", m[2]}:  # it says what a name stands for
        last.update({(m[1], 0): parts[-1]})
        for k in range(1, 5):
            last.pop((m[1], k), None)
        return False
    if m := re.match(r"^(\w)('*)\((-?\d+)\)$", parts[0].strip()):  # a value at a place
        rule = last[m[1], len(m[2])]
        assert all(is_near(value(rule, {n: float(m[3]) for n in letters(rule)}), value(p)) for p in parts[1:]), f"CA{lesson}: {tex}"
        return True
    assert any(is_true(tex, world, last) for world in WORLDS.get(lesson, [rules])), f"CA{lesson}: {tex}"
    return True


@pytest.mark.parametrize("lesson", range(16))
def test_every_equation_is_true(lesson):
    text, count, last = text_of(lesson), 0, {}
    for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", text, flags=re.S | re.M):
        left = ""
        for tex in split(found[1]) if found[1] else [found[2]]:
            left = left if tex.startswith("=") else tex.split("=")[0]
            tex = left + tex if tex.startswith("=") else tex
            count += sum(check_equation(part, lesson, last) for part in re.split(r"\\qquad", tex))
    assert count > 0


def table(lesson: int, head: str) -> list[list[str]]:
    """The rows of formulas below a head."""
    rows = text_of(lesson).split(head)[1].split("\n\n")[0].splitlines()[2:]
    return [[(INLINE.search(c) or [c, c])[1].strip() for c in r.strip("| ").split(" | ")] for r in rows]


def is_slope(f: str, d: str) -> bool:
    return all(is_near(near_slope(lambda t: value(f, rules(t)), x), value(d, rules(x)), ROOM) for x in PLACES)


def test_the_tables_are_right():
    for lesson in (1, 10):
        of, to = (next(re.findall(r"`([^`]+)`|\? ", line)[1:] for line in text_of(lesson).splitlines() if line.startswith(f"| $`f{p}(x)`$ |")) for p in ("", "'"))
        assert len(of) == len(to) >= 4
        for f, d in zip(of, to):
            assert is_slope(f or r"\ln x", d), (lesson, f)
    rows = table(7, "| Function | Inside | Derivative |")
    assert len(rows) == 5 and all(is_slope(f, d) for f, _, d in rows)
    rows = table(15, "| $`f(x)`$ | $`f'(x)`$ | Lesson |")
    assert len(rows) == 9 and all(is_slope(f, d) for f, d, _ in rows)
    bases = re.search(r"^\| \$`\\frac\{a\^h.*?goes to \| (.+) \|$", text_of(9), flags=re.M)[1].split(" | ")
    assert all(abs(math.log(b) - float(said)) < 5e-4 for b, said in zip((2, 2.5, math.e, 3, 4), bases, strict=True))


def test_what_the_text_says_in_words():
    for line, said in [("tangent(x^3 - 2x, 1)", "y = x - 2"), ("implicit(x^3 + y^3 = 6x*y, (3, 3))", "-1"), ("implicit(x^2 + y^2 = 25, (3, 4))", "-3/4"), ("diff((x^2 - 1)/(x + 1))", "1"), ("solve(diff(x^3 - 3x) = 0)", "x = -1 or x = 1"),
                       ("solve(diff(x^2*(x + 1)^3) = 0)", "x = -1 or x = -2/5 or x = 0"), ("diff(30t - 5t^2, t, 2)", "-10"), ("diff(sin(x), x, 2)", "-sin(x)"), ("diff((x^3 + 2x)/x^2)", "1 - 2/x^2"),
                       ("limit((cos(h) - 1)/h, h, 0)", "0"), ("subs(diff(ln(x^2*sqrt(x + 1)/(x + 3)^4)), x = 1)", "5/4"), ("limit(sin(x*pi/180)/x, x, 0)", "pi/180"), ("diff(ln(5x))", "1/x")]:
        assert run(line).text == said, line


def shown(line: str) -> float:
    return compile_real(expr(run(line).text))({})


def typed(tex: str) -> str:
    """The formula of a problem as a line for the math tools."""
    return plain(re.sub(r"(?<=\^)\{([^{}]*)\}", r"(\1)", tex))


def check_practice(key: str, problem: str, answer: str, line: str) -> None:
    said = INLINE.findall(answer)
    what, _, about = line.partition(": ") if re.match(r"[a-z]+: ", line) else ("", "", line)
    if what == "word":
        tool, found, start = about.split(" -> ")
        assert run(tool).text == found and answer.startswith(start), f"{key}: {run(tool).text}"
    elif what == "places":
        assert [value(s.split("=")[-1]) for s in re.split(r" or ", answer.replace("$`", "").replace("`$", ""))] == [value(p.split("=")[1]) for p in run(about).text.split(" or ")], key
    elif what in ("same", "line") or line == "d":
        formula = INLINE.search(problem)[1] if line == "d" else ""
        tool = f"diff({typed(formula)}, x)" if formula else about
        ours, theirs = said[0].split("=")[-1], run(tool).text.split("=")[-1]
        for v in PLACES:
            world = {"x": v, "y": 1.3 + v, "t": v}
            assert is_near(value(ours, world), compile_real(expr(theirs))(world)), f"{key}: it's {theirs}"
        if formula:
            assert is_slope(formula, ours), f"{key}: {formula}"
    else:
        a, b = value(said[0]), shown(line)
        assert is_near(a, b), f"{key}: it's {b}"


def practice(path) -> tuple[dict, dict]:
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    return tuple(dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    problems, answers = practice(path)
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number in problems:
        check_practice(key := f"{number_of(path)}.{number}", problems[number], answers[number], LINES[key])


def test_every_line_is_used():
    assert LINES.keys() == {f"{number_of(p)}.{n}" for p in LESSONS for n in practice(p)[0]}


def test_the_checks_can_fail():
    for key, problem, answer in [("1.1", "$`x^5`$", "$`5x^5`$"), ("0.4", "", "It climbs."), ("2.6", "", "$`y = 2x + 9`$"), ("5.8", "", "$`x = 1`$"), ("11.3", "", r"$`-\dfrac{x}{y}`$"), ("7.7", "", "$`5`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer, LINES[key])
    for lesson, tex in [(1, r"\frac{d}{dx} x^n = n x^n"), (4, r"(u \cdot v)' = u' \cdot v'"), (5, r"\left(\frac{u}{v}\right)' = \frac{u \cdot v' - u' \cdot v}{v^2}"), (6, r"\frac{d}{dx} \cos x = \sin x"), (7, r"f(g(x))' = f'(g(x))"),
                        (9, r"\frac{d}{dx} 2^x = 2^x"), (11, r"y' = \frac{x}{y}"), (12, r"\frac{d}{dx} \arctan x = \frac{1}{1 - x^2}"), (13, r"\frac{y'}{y} = \ln x")]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson, {})
    with pytest.raises(AssertionError):
        check_equation("f'(x) = 3x", 0, {("f", 0): "x^2"})
