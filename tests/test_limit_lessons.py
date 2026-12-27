"""The lessons about limits are right: every formula, table and answer is worked out again.

``texmath`` works out the TeX without SparkQuill. A limit is checked with numbers close to its place. The answers to the practice problems
come from the math tools.
"""
import itertools
import math
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.errors import MathDomainError
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, PRECALCULUS
from .test_matrix_lessons import split
from .texmath import is_near, letters, value

LESSONS = [p for p in PRECALCULUS if int(p.name[:2]) >= 39]
LIMIT = re.compile(r"\\lim_\{(\w) \\to (-?)(\\infty|\w+)(\^[+-])?\}")
INFINITE = {r"\infty": math.inf, r"-\infty": -math.inf}
CLOSE, FAR = 1e-5, 1e5

#: What the letters of each lesson stand for, more than one world where an equation has to be true for every number.
XS = [{"x": x} for x in (0.37, 2.4)]
CURVE = [{"x": x, "h": h, "a": 1.3, "f": lambda x: x * x, "f'": lambda x: 2 * x} for x, h in ((0.7, 0.2), (3.1, -0.4))]
WORLDS = {
    39: [{"x": 3.7, "f": lambda x: (x * x - 4) / (x - 2)}],
    40: [{"p": lambda t: 3 * math.ceil(t)}],
    41: [{"f": lambda x: 5 + x, "g": lambda x: -2 * x ** 3, "x": 1}],
    42: XS, 43: [{**w, "a": 2.2, "b": 0.9} for w in XS], 44: [{"k": 4, "f": lambda x: x * x + 1, "a": 1, "x": 1}],
    45: [{"x": 0.6, "f": lambda x: x ** 3 - x - 1}],
    46: XS, 47: XS, 48: XS,
    49: [{"h": h, "a": 0, "s": lambda t: 5 * t * t, "V": lambda t: 100 - 12 * t + t * t / 2} for h in (0.3, 2.1)],
    50: CURVE, 51: CURVE,
    52: [{"n": n, "k": k} for n, k in ((3, 2), (10, 7))],
    53: XS,
}
#: Equations that aren't meant to be true for the numbers above: other examples, definitions, and numbers put in on the way.
OTHERS = {
    39: {r"x = 2", "g(x) = x + 1", "g(1) = 5"}, 45: {"x^3 = x + 1"}, 46: {"x = 0.001", "x = 2", "r = 0"},
    47: {r"y = \frac{1}{2}", "y = L", "x = 996", "x = 1000", r"\lim_{x \to \infty} \frac{x^{100}}{2^x} = 0"}, 49: {"s(t) = 5t^2", "V(t) = 100 - 12t + 0.5t^2", "h = 0"},
    50: {"y = x^2", "x = 3", "y = 6(x - 3) + 9", "y = 6x - 9", "y = 0", "y = x^3", "y = f'(a)(x - a) + f(a)"}, 52: {"y = x^2", "v(t) = 10t"},
    53: {"y = f'(a)(x - a) + f(a)"},
}
#: How each practice problem is solved. "none:" is a limit that doesn't exist, "same:" an answer with a letter, "line:" the equation of a line,
#: "word:" starts the answer if the tool comes to the value behind the arrow.
LINES = {
    "39.1": "limit(2x + 1, x, 3)", "39.2": "limit(x + 3, x, 5)", "39.3": "3.01 + 3", "39.4": "limit((x^2 - 9)/(x - 3), x, 3)", "39.5": "1", "39.6": "limit(2x, x, 4)", "39.7": "0.03/3", "39.8": "word: limit((x^2 - 4)/(x - 2), x, 2) -> 4 -> No.",
    "40.1": "limit(3ceil(x), x, 2, left)", "40.2": "limit(3ceil(x), x, 2, right)", "40.3": "limit(3ceil(x), x, 2.5)", "40.4": "limit(abs(x)/x, x, 0, left)", "40.5": "limit(abs(x - 3)/(x - 3), x, 3, right)", "40.6": "limit(5 - x, x, 1, right)",
    "40.7": "word: limit(2x + 1, x, 1) -> 3 -> No.", "40.8": "limit(x + 4, x, 2)",
    "41.1": "limit(x^2 - 2x, x, 3)", "41.2": "limit(2x^3 + 5, x, -1)", "41.3": "limit((x + 4)/(x^2 - 1), x, 2)", "41.4": "limit(sqrt(3x - 2), x, 6)", "41.5": "limit(cos(x)/(e^x + 1), x, 0)", "41.6": "3*6 + 2", "41.7": "6*(-2)^2", "41.8": "sqrt(6 - 10 + 8)", "41.9": "10 - 2^2",
    "42.1": "limit((x^2 - 25)/(x - 5), x, 5)", "42.2": "limit((x^2 + 7x)/x, x, 0)", "42.3": "limit((x^2 - 5x + 6)/(x - 3), x, 3)", "42.4": "limit((x + 2)/(x^2 - 4), x, -2)", "42.5": "limit((x^2 + 3x - 4)/(x^2 - 1), x, 1)",
    "42.6": "limit((x^3 - 8)/(x - 2), x, 2)", "42.7": "limit(((x + 3)^2 - 9)/x, x, 0)", "42.8": "limit((x - 4)/(x^2 + 1), x, 4)", "42.9": "(12 - 9)/3",
    "43.1": "limit((sqrt(x + 4) - 2)/x, x, 0)", "43.2": "limit((x - 9)/(sqrt(x) - 3), x, 9)", "43.3": "limit((sqrt(x + 3) - 2)/(x - 1), x, 1)", "43.4": "limit((1/(x + 3) - 1/3)/x, x, 0)", "43.5": "limit((1/x - 1/2)/(x - 2), x, 2)",
    "43.6": "limit(x/(sqrt(x + 1) - 1), x, 0)", "43.7": "limit((sqrt(1 + x) - sqrt(1 - x))/x, x, 0)", "43.8": "limit(sqrt(x + 4)/(x - 2), x, 5)",
    "44.1": "word: degree(x^3 - 5x) -> 3 -> Yes", "44.2": "place: x - 7", "44.3": "word: asymptotes((x + 1)/(x - 7)) -> x = 7, y = 1 -> A wall.", "44.4": "word: limit((x^2 - 1)/(x - 1), x, 1) -> 2 -> A hole", "44.5": "limit((x^2 - 1)/(x - 1), x, 1)",
    "44.6": "3*2 - 1 - 2", "44.7": "(2*3 + 12)/3^2", "44.8": "limit((x^2 - x - 6)/(x - 3), x, 3)",
    "45.1": "word: -3*2 -> -6 -> Yes", "45.2": "word: 2 < 6 and 6 < 9 -> true -> Yes", "45.3": "(1^2 - 3)*(2^2 - 3)", "45.4": "all: 1; 2; 1^3 + 1 - 5; 2^3 + 2 - 5", "45.5": "all: 1.5; 2; 1.5^2 - 3", "45.6": "8/2^5", "45.7": "ceil(log(100, 2))", "45.8": "word: solve(1/(x - 2) = 0) -> no solution -> No.",
    "46.1": "limit(1/(x - 3), x, 3, right)", "46.2": "limit(1/(x - 3), x, 3, left)", "46.3": "none: limit(1/(x - 3), x, 3)", "46.4": "limit(5/(x - 1)^2, x, 1)", "46.5": "limit(-2/(x - 4)^2, x, 4)", "46.6": "limit((x + 2)/(x - 1), x, 1, left)",
    "46.7": "limit(x/(x^2 - 4), x, 2, right)", "46.8": "none: limit((x + 1)/x^3, x, 0)", "46.9": "limit((x^2 - 4)/(x - 2)^3, x, 2)",
    "47.1": "limit((8x + 3)/(2x - 1), x, inf)", "47.2": "limit((x^2 + 1)/(4x^2 - x), x, -inf)", "47.3": "limit(7x/(x^2 + 1), x, inf)", "47.4": "limit(x^3/(x^2 + 9), x, inf)", "47.5": "limit(sqrt(9x^2 + 2)/x, x, -inf)", "47.6": "limit(sqrt(x^2 + 10x) - x, x, inf)",
    "47.7": "limit(x^5/e^x, x, inf)", "47.8": "limit(20/(1 + 3e^(-x)), x, inf)", "47.9": "limit(x - x^2, x, inf)",
    "48.1": "limit(sin(3x)/x, x, 0)", "48.2": "limit(sin(x)/(4x), x, 0)", "48.3": "limit(sin(6x)/(2x), x, 0)", "48.4": "limit(sin(2x)/sin(7x), x, 0)", "48.5": "limit(tan(x)/x, x, 0)", "48.6": "limit(x*cos(1/x), x, 0)", "48.7": "limit(4 - x^2, x, 0)",
    "48.8": "limit(cos(x)/x^2, x, inf)", "48.9": "limit((1 - cos(x))/x^2, x, 0)",
    "49.1": "rate(5x^2, 1, 3)", "49.2": "same: (5(1 + h)^2 - 5)/h", "49.3": "diffquotient(5x^2, 1)", "49.4": "diffquotient(x^2 + 1, 3)", "49.5": "diffquotient(7x - 4, 10)", "49.6": "diffquotient(x^2 - 6x, 3)", "49.7": "diffquotient(1/x, 2)", "49.8": "diffquotient(2x^2 + 3x, 4)",
    "50.1": "same: ((2 + h)^2 - 4)/h", "50.2": "diffquotient(x^2, 2)", "50.3": "line: tangent(x^2, 2)", "50.4": "diffquotient(x^2, -1)", "50.5": "line: tangent(x^2 + 2x, 0)", "50.6": "line: tangent(1/x, 1)", "50.7": "place: 2x - 8", "50.8": "3 + 0.6/6",
    "51.1": "same: diffquotient(5x)", "51.2": "same: diffquotient(x^2 + 3x)", "51.3": "same: diffquotient(3x^2 - 4)", "51.4": "same: diffquotient(x^3 - 2x)", "51.5": "same: diffquotient(4/x)", "51.6": "same: diffquotient(6sqrt(x))", "51.7": "diffquotient(x^3, 2)",
    "51.8": "place: 2x - 10", "51.9": "none: diffquotient(abs(x - 3), 3)",
    "52.1": "(8 - 2)/12", "52.2": "rectangles(x^2, 0, 3, 3)", "52.3": "rectangles(x^2, 0, 3, 3, left)", "52.4": "rectangles(2x, 0, 4, 4)", "52.5": "integrate(2x, 0, 4)", "52.6": "limit((8n^2 + 6n + 1)/(3n^2), n, inf)", "52.7": "integrate(4t, 0, 5)", "52.8": "integrate(6x^2, 0, 1)",
    "53.1": "sqrt(12 + 3^2 + 2^2)", "53.2": "sqrt(25 - 9)", "53.3": "[2*3, 3^2 - 1]", "53.4": "dot([1, 2, 3], [4, -1, 2])", "53.5": "norm([2, 3, 6])", "53.6": "[6 - 5, 3, 5 - 3]", "53.7": "det([[4, 3], [2, 5]])", "53.8": "same: 5/((x + 1)(x - 4))",
    "53.9": "limit((x^2 - 16)/(x - 4), x, 4)", "53.10": "limit((6x^2 - x)/(2x^2 + 3), x, inf)", "53.11": "limit(sin(9x)/(3x), x, 0)", "53.12": "line: tangent(x^2 - 3, 2)",
}


def number_of(path) -> int:
    return int(path.name[:2])


def text_of(lesson: int) -> str:
    """The text before the practice problems, without graphs."""
    path = next(p for p in LESSONS if number_of(p) == lesson)
    return re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M).split("## Practice")[0]


def comes_to(tex: str, world: dict) -> list[float]:
    """The values of one side of an equation. A limit has one from each side of its place, with numbers close by."""
    tex = tex.strip()
    if tex in INFINITE:
        return [INFINITE[tex]]
    m = LIMIT.match(tex)
    if not m:
        return [value(tex, world)]
    letter, minus, place, side = m.groups()
    sign = -1 if minus else 1
    if place == r"\infty":
        places = [sign * FAR]
    else:
        at = sign * (float(place) if place.isdigit() else world[place])
        places = [at + s * CLOSE for s in ([1] if side == "^+" else [-1] if side == "^-" else [-1, 1])]
    return [value(tex[m.end():], {**world, letter: p}) for p in places]


def agree(a: float, b: float, room: float) -> bool:
    if math.inf in (abs(a), abs(b)):
        size = b if abs(a) == math.inf else a
        return a == b or abs(size) > 1e4 and (a > 0) == (b > 0)
    return is_near(a, b, room)


def check_equation(tex: str, lesson: int) -> None:
    parts = [s for s in re.split(r"(?<![\\<>])=", tex) if s.strip()]
    if len(parts) < 2 or re.search(r"\\(dots|ne|le|text|begin|sum)(?![a-z])|[<>]", tex) or tex in OTHERS.get(lesson, ()):
        return
    for world in WORLDS[lesson]:
        missing = letters(LIMIT.sub("", tex)) - world.keys() - set(re.findall(r"\\lim_\{(\w)", tex))
        assert not missing, f"PC{lesson}: no value for {missing} in {tex}"
        for a, b in itertools.pairwise(parts):
            room = 1e-3 if LIMIT.search(a + b) else 1e-7
            assert all(agree(p, q, room) for p in comes_to(a, world) for q in comes_to(b, world)), f"PC{lesson}: {tex}"


@pytest.mark.parametrize("lesson", range(39, 54))
def test_every_equation_is_true(lesson):
    text, count = text_of(lesson), 0
    for tex in [*(t for b in BLOCK.findall(text) for t in split(b)), *INLINE.findall(BLOCK.sub("", text))]:
        check_equation(tex, lesson)
        count += "=" in tex
    assert count > 0


def rows(lesson: int, start: str) -> list[float]:
    """The numbers of one row of a table."""
    line = next(t for t in text_of(lesson).splitlines() if t.startswith(f"| {start}"))
    return [math.nan if c.strip() == "none" else float(c) for c in line.removeprefix(f"| {start}").strip(" |").split("|")]


def test_the_tables_are_right():
    near = {39: [("$`x`$", "$`f(x)`$", lambda x: x + 2)], 46: [("$`x`$", r"$`\frac{1}{x}`$", lambda x: 1 / x)], 47: [("$`x`$", r"$`\ln x`$", math.log)]}
    for lesson, tables in near.items():
        for head, row, f in tables:
            for x, y in zip(rows(lesson, head), rows(lesson, row), strict=True):
                assert math.isnan(y) or abs(f(x) - y) < 0.051 if lesson == 47 else math.isnan(y) or is_near(f(x), y), (lesson, x)
    assert rows(47, "$`x^3`$") == [x ** 3 for x in rows(47, "$`x`$")]
    for end in ("3", "2.1", "2.01", "2.001"):  # the stone
        distance, time, speed = rows(49, f"{end} |")
        assert is_near(time, float(end) - 2) and is_near(distance, 5 * float(end) ** 2 - 20) and is_near(speed, distance / time)
    for n in (5, 10, 100, 1000):  # the strips
        left, right = rows(52, f"{n} |")
        assert is_near(left, sum((k / n) ** 2 for k in range(n)) / n) and is_near(right, sum((k / n) ** 2 for k in range(1, n + 1)) / n)
    halves = re.findall(r"^\| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([-\d.]+) \|$", text_of(45), flags=re.M)
    assert [list(r) for r in halves] == run("bisect(x^3 - x - 1, 1, 2, 4)").table["rows"]


def test_what_the_text_says_in_words():
    for line, said in [("limit(x^2*sin(1/x), x, 0)", "0"), ("limit(sin(x)/x, x, 0)", "1"), ("limit(sin(x)/x, x, inf)", "0"), ("limit((1 - cos(x))/x, x, 0)", "0"), ("limit(ln(x), x, 0)", "-inf"), ("limit(x^100/2^x, x, inf)", "0"),
                       ("limit((x - 5)/(x - 2), x, 2, left)", "inf"), ("limit((x - 5)/(x - 2), x, 2, right)", "-inf"), ("limit(sqrt(4x^2 + 1)/x, x, -inf)", "-2"), ("limit(sqrt(x^2 + 6x) - x, x, inf)", "3"),
                       ("limit((x^3 - 1)/(x - 1), x, 1)", "3"), ("limit((sqrt(x + 9) - 3)/x, x, 0)", "1/6"), ("limit((x - 4)/(sqrt(x) - 2), x, 4)", "4"), ("limit((1/(x + 2) - 1/2)/x, x, 0)", "-1/4"),
                       ("limit(sin(x*pi/180)/x, x, 0)", "pi/180"), ("integrate(x^2, 0, 1)", "1/3"), ("integrate(10t, 0, 3)", "45"), ("diffquotient(sqrt(x), 4)", "1/4"), ("tangent(x^2, 3)", "y = 6x - 9"), ("diffquotient(1/x)", "-1/x^2"),
                       ("diffquotient(sqrt(x))", "1/(2sqrt(x))"), ("diffquotient(x^3)", "3x^2"), ("diffquotient(4x^2 + 3x - 7)", "8x + 3")]:
        assert run(line).text == said, line
    assert 996 ** 100 < 2 ** 997 and 990 ** 100 > 2 ** 990 and abs(math.sqrt(1006000) - 1000 - 2.9955) < 1e-4 and abs(math.sqrt(4.1) - 2.0248) < 1e-4
    assert abs(run("bisect(x^3 - x - 1, 1, 2, 30)").value - 1.3247) < 5e-5


def shown(line: str):
    """What a tool finds, as a number or a point."""
    found = re.sub(r"(\d)sqrt", r"\1*sqrt", run(line).text)
    out = eval(found, {"__builtins__": {}, "sqrt": math.sqrt, "inf": math.inf})  # noqa: S307 (our own answers)
    return tuple(out) if isinstance(out, list) else out


def said_value(tex: str):
    return INFINITE[tex] if tex in INFINITE else value(tex)


def check_practice(key: str, answer: str) -> None:
    said = INLINE.findall(answer)
    line = LINES[key]
    what, _, about = line.partition(": ") if re.match(r"[a-z]+: ", line) else ("", "", line)
    if what == "word":
        tool, found, start = about.split(" -> ")
        assert run(tool).text == found and answer.startswith(start), f"{key}: {run(tool).text}"
    elif what == "none":
        assert answer.startswith(("None", "No")), key
        with pytest.raises(MathDomainError):
            run(about)
    elif what == "all":
        for tex, tool in zip(said, about.split("; ")):
            assert is_near(value(tex.split("=")[-1]), shown(tool)), key
    elif what == "place":
        assert is_near(value(said[0].split("=")[1]), float(run(f"solve({about} = 0)").text.split("=")[1])), key
    elif what in ("same", "line"):
        ours, theirs = said[0].split("=")[-1], run(about).text.split("=")[-1]
        for v in (0.7, 2.9):
            world = {"x": v, "h": v}
            assert is_near(value(ours, world), compile_real(expr(theirs))(world)), f"{key}: it's {theirs}"
    else:
        a, b = said_value(said[0].split("=")[-1]), shown(line)
        assert a == b or b not in INFINITE.values() and is_near(a, b), f"{key}: it's {b}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number in problems:
        check_practice(f"{number_of(path)}.{number}", answers[number])


def test_the_limits_in_the_problems_are_the_ones_that_are_checked():
    """A problem that is only a limit is worked out from its own TeX, too."""
    count = 0
    for path in LESSONS:
        problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)).groups())
        for number, problem in problems.items():
            found = re.search(r"`(\\lim_\{x[^`]+)`", problem)
            said = INLINE.findall(answers[number])
            if not found or not said or re.search(r"[|]|p\(x\)|ax|\+ k|e\^x", found[1]) or answers[number].startswith("None"):
                continue
            for y in comes_to(found[1], {}):
                assert agree(y, said_value(said[0]), 1e-3), f"PC{number_of(path)}, problem {number}: about {y}"
            count += 1
    assert count > 45


def test_every_line_is_used():
    assert len(LINES) == sum(len(ITEM.findall(p.read_text(encoding="utf-8").split("## Practice")[1].split(":::solution")[0])) for p in LESSONS)


def test_the_checks_can_fail():
    for key, answer in [("42.1", "$`5`$"), ("46.1", r"$`-\infty`$"), ("46.3", r"$`\infty`$"), ("49.2", "$`10 - 5h`$"), ("50.3", "$`y = 4x + 4`$"), ("51.6", r"$`\dfrac{6}{\sqrt{x}}`$"), ("45.1", "No."), ("52.2", "$`5`$"), ("44.2", "At $`x = -7`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, answer)
    for lesson, tex in [(42, r"\frac{x^3 - 1}{x - 1} = x^2 - x + 1"), (42, r"\lim_{x \to 2} \frac{x + 3}{x + 2} = \frac{4}{5}"), (46, r"\lim_{x \to 0^-} \frac{1}{x} = \infty"), (47, r"\lim_{x \to \infty} \frac{\ln x}{x} = 1"),
                        (49, r"\frac{s(2 + h) - s(2)}{h} = 20 - 5h"), (51, r"\frac{(x + h)^3 - x^3}{h} = 3x^2 + 3xh"), (40, r"\lim_{x \to 1} p(x) = 3")]:
        with pytest.raises(AssertionError):
            check_equation(tex, lesson)
