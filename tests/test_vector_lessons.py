"""The lessons about vectors, polar coordinates and polar form are right: every formula and every answer is worked out again.

A formula with letters is tried with several vectors, angles and complex numbers. The letters of a curve, such as ``r = 4\\cos\\theta``,
stand for its points, so its equations are compared through the points they have.
"""
import itertools
import math
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.errors import MathDomainError, MathError
from sparkquill.mathkit import check_answer, run
from sparkquill.mathkit.algebra import Solutions
from sparkquill.mathkit.expr import evalf, parts_of

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, TRIGONOMETRY, rows
from .test_trigonometry_lessons import UNIT_5, check_triangle_block, plain

LESSONS = [p for p in TRIGONOMETRY if int(p.name[:2]) >= UNIT_5.stop]
#: The lesson about equations of curves.
CURVES = "64"
#: For each practice problem, a line for the math tools that gives the answer.
LINES = {
    "57.1": "norm([5, 12])", "57.2": "norm([-8, 6])", "57.3": "norm([2, 2])", "57.4": "[4, 6] - [1, 2]", "57.5": "[2, 3] - [5, -1]", "57.6": "[4, 4] + [2, -3]", "57.7": "[7, 1] - [3, -2]", "57.8": "sqrt(10^2 - 8^2)",
    "58.1": "frompolar(10, 30°)", "58.2": "frompolar(6, 120°)", "58.3": "frompolar(8, 200°)", "58.4": "degrees(arg(1 + i))", "58.5": "degrees(arg(-2 + 2sqrt(3)i))", "58.6": "360 + degrees(arg(5 - 12i))", "58.7": "360 + degrees(arg(-4 - 3i))",
    "58.8": "50sin(60°)", "58.9": "25cos(40°)",
    "59.1": "[2, -1] + [3, 5]", "59.2": "[2, -1] - [3, 5]", "59.3": "4*[2, -1]", "59.4": "2*[2, -1] - [3, 5]", "59.5": "norm([2, -1] + [3, 5])", "59.6": "unit([6, 8])", "59.7": "10*unit([3, -4])", "59.8": "3*4", "59.9": "[2, 10] + 1/3*([8, 1] - [2, 10])",
    "60.1": "hypot(2, 1.5)", "60.2": "60/2*1.5", "60.3": "norm([10, 0] + [0, 24])", "60.4": "norm(frompolar(50, 0) + frompolar(50, 120°))", "60.5": "norm([0, 500] + [50, 0])", "60.6": "sqrt(13^2 - 5^2)", "60.7": "degrees(asin(5/13))",
    "60.8": "-1*([3, -7] + [-5, 2])", "60.9": "40/(2sin(45°))",
    "61.1": "dot([2, 3], [4, -1])", "61.2": "dot([1, 7], [-7, 1])", "61.3": "degrees(angle([1, 0], [1, sqrt(3)]))", "61.4": "degrees(angle([3, 4], [4, 3]))", "61.5": "degrees(angle([2, 1], [-1, 3]))", "61.6": "6*2/3", "61.7": "5*8*cos(120°)",
    "61.8": "degrees(acos(42/(6*7)))", "61.9": "degrees(angle([5, 3] - [1, 1], [2, 4] - [1, 1]))",
    "62.1": "dot([7, 1], [3, 4])/norm([3, 4])", "62.2": "proj([5, -3], [1, 0])", "62.3": "proj([2, 6], [1, 1])", "62.4": "[2, 6] - proj([2, 6], [1, 1])", "62.5": "norm([2, 6] - proj([2, 6], [1, 1]))", "62.6": "80*25*cos(60°)",
    "62.7": "dot([10, -4], [3, 5])", "62.8": "dot([-3, 1], [4, 3])/norm([4, 3])", "62.9": "300sin(25°)",
    "63.1": "frompolar(4, 90°)", "63.2": "frompolar(6, 210°)", "63.3": "frompolar(2sqrt(2), 315°)", "63.4": "polar([0, -5]) + [0, 2pi]", "63.5": "polar([-1, 1])", "63.6": "polar([1, -sqrt(3)]) + [0, 2pi]", "63.7": "mod(760, 360)", "63.8": "polar(frompolar(-2, 30°)) + [0, 2pi]",
    "63.9": "norm(frompolar(3, 20°) - frompolar(4, 110°))",
    "64.2": "[0, 6/2]", "64.3": "10/2", "64.4": "10cos(60°)", "64.6": "degrees(arg(1 + i))",
    "65.1": "1 + cos(90°)", "65.2": "degrees(acos(-1))", "65.3": "3 + 2", "65.4": "3 - 2", "65.8": "90/2", "65.9": "2*15*2pi/(2pi)",
    "66.1": "abs(1 - sqrt(3)i)", "66.2": "360 + degrees(arg(1 - sqrt(3)i))", "66.3": "degrees(arg(-3 + 4i))", "66.4": "degrees(arg(-7))", "66.5": "4(cos(90°) + i*sin(90°))", "66.6": "2(cos(225°) + i*sin(225°))", "66.7": "2 + 2i", "66.8": "-3i",
    "66.9": "abs(cos(77°) + i*sin(77°))",
    "67.1": "2(cos(50°) + i*sin(50°))*4(cos(40°) + i*sin(40°))", "67.2": "12(cos(200°) + i*sin(200°))/(3(cos(20°) + i*sin(20°)))", "67.3": "mod(100 + 300, 360)", "67.4": "mod(-70, 360)", "67.5": "6(cos(60°) + i*sin(60°))", "67.6": "(1 + 2i)*i",
    "67.7": "cos(45°) + i*sin(45°)", "67.8": "360 - 25", "67.9": "(2 + 5i)*(cos(120°) + i*sin(120°))",
    "68.1": "(1 + i)^8", "68.2": "(sqrt(3) + i)^6", "68.3": "(1 + sqrt(3)i)^5", "68.4": "demoivre(cos(10°) + i*sin(10°), 9)", "68.5": "(-1 + i)^6", "68.6": "demoivre(1/2 + sqrt(3)/2*i, 100)", "68.7": "(1 - i)^(-2)", "68.8": "360/5", "68.9": "abs((3 + 4i)^3)",
    "69.1": "roots(i, 2)", "69.2": "roots(1, 3)", "69.3": "roots(-16, 4)", "69.4": "roots(-8i, 3)", "69.5": "360/12", "69.6": "roots(3 + 4i, 2)", "69.8": "10 + 4*360/5",
    "70.1": "sin(240°)", "70.2": "30*2", "70.3": "period(3cos(4x))", "70.4": "amplitude(5sin(x) + 12cos(x))", "70.5": "cos(75°)", "70.6": "simplify((1 - cos(x)^2)/sin(x))", "70.7": "acos(-1/2)", "70.8": "solve(2sin(x) = 1, 0 <= x < 2pi)",
    "70.9": "sqrt(7^2 + 8^2 - 2*7*8*cos(120°))", "70.10": "7*8*sin(30°)/2", "70.11": "degrees(angle([1, 2], [3, 1]))", "70.12": "(1 - i)^6",
}
VECTOR = r"(?:〈[abpsvF]〉|\([^()]*,[^()]*\))"
LETTER = re.compile(r"〈\w+〉|(?<![A-Za-z])(?!i(?![A-Za-z]))[A-Za-z](?![A-Za-z])")
#: A name that is defined, not calculated.
NAME = re.compile(r"\s*(〈\w+〉|[A-Zabnprvwxyz])\s*")


def readable(tex: str) -> str:
    r"""One side of an equation as a line for the math tools: ``\vec{a}`` is 〈a〉, and its first component 〈ax〉."""
    tex = re.sub(r"(?<!sin)(?<!cos)(?<!tan)\^\{([^{}\\]+)\}", r"^(\1)", tex)
    tex = re.sub(r"\\vec\{(\w)\}", r"〈\1〉", tex.replace(r"{-3}\vec", r"-3\vec"))
    tex = re.sub(r"(?<![A-Za-z\\])([abv])_([xy])(?![a-z])", r"〈\1\2〉", tex)
    tex = re.sub(r"\\(alpha|beta)(?![a-z])", lambda m: f" {m[1][0]} ", tex)
    tex = re.sub(r"(?<![A-Za-z\\])([abn])([bi])(?![a-z])", r"\1 \2", tex).replace(r"n\theta", r"n \theta")
    tex = re.sub(rf"({VECTOR})\s*\\cdot\s*({VECTOR})", r"dot(\1, \2)", tex)
    return plain(re.sub(r"\|([^|]*)\|", r"abs(\1)", tex))


def numbers(line: str, place: dict[str, str] | None = None) -> list[complex]:
    """What a line comes to: one complex number, or one for each component of a vector."""
    if place:
        line = LETTER.sub(lambda m: place[m[0]] if place[m[0]][0] == "[" else f"({place[m[0]]})", line)
    try:
        found = run(line).value
    except MathError as err:
        raise AssertionError(f"{line}: {err.message}") from err
    if isinstance(found, float):
        return [complex(found)]
    found = found if isinstance(found, list) else [found]
    return [complex(*(evalf(p) for p in parts_of(v))) for v in found]


def is_near(a: list[complex], b: list[complex]) -> bool:
    return len(a) == len(b) and all(abs(x - y) <= 1e-7 * max(1, abs(x)) for x, y in zip(a, b))


def a_place(a: tuple, b: tuple, angle: float | None) -> dict[str, str]:
    """Values for all letters. The angle is the direction of v, or the one between a and b."""
    (ax, ay), (bx, by) = a, b
    x, y, dot = ax, ay, ax * bx + ay * by
    between = math.acos(dot / math.hypot(*a) / math.hypot(*b))
    p = [dot / (bx * bx + by * by) * v for v in b]
    out = {"〈a〉": [ax, ay], "〈b〉": [bx, by], "〈v〉": [x, y], "〈p〉": p, "〈ax〉": ax, "〈ay〉": ay, "〈bx〉": bx, "〈by〉": by, "〈vx〉": x, "〈vy〉": y,
           "x": x, "y": y, "r": math.hypot(x, y), "w": math.atan2(y, x) if angle is None else between, "a": 0.7, "b": 1.9, "n": 3, "z": f"{x} + ({y})*i"}
    return {k: str(v) for k, v in out.items()}


PAIRS = [((1.2, 2.5), (3.1, -0.4)), ((-2.3, 0.6), (-1.5, -2.2)), ((0.8, -1.7), (2.2, 1.9))]
DIRECTION, BETWEEN = ([a_place(a, b, kind) for a, b in PAIRS] for kind in (None, 1))


def check_rounding(exact: list[complex], said: str, where: str) -> None:
    """Every number of a side is rounded right, also in a vector or a complex number."""
    digits = max([len(d) for d in re.findall(r"\.(\d+)", said)] or [0])
    if "°" in said:
        exact, said = [math.degrees(v.real) for v in exact], said.replace("°", "")
    for a, b in zip(exact, numbers(said), strict=True):
        for x, y in ((complex(a).real, b.real), (complex(a).imag, b.imag)):
            assert abs(x - y) <= 0.5001 * 10 ** -digits, f"{where}: it's {exact}, not {said}"


def check_line(tex: str, where: str) -> None:
    """Sides without letters are equal. If all have letters, they're equal for every vector and angle."""
    chain, *about = (readable(t) for t in tex.split(r"\approx"))
    sides = [s for s in chain.split("=") if s.strip() and not NAME.fullmatch(s)]
    plain_ones = [s for s in sides if not LETTER.search(s)]
    known = [s for s in chain.split("=") if set(LETTER.findall(s)) <= DIRECTION[0].keys()]
    if plain_ones or not sides or len(known) < 2:
        for a, b in itertools.pairwise(plain_ones):
            assert is_near(numbers(a), numbers(b)), f"{where}: {a} is not {b}"
    else:
        assert any(all(is_near(numbers(known[0], p), numbers(s, p)) for p in places for s in known[1:]) for places in (DIRECTION, BETWEEN)), f"{where}: {tex}"
    if about:
        first, *more = about[0].split("=")
        if plain_ones:
            check_rounding(numbers(plain_ones[-1]), first, where)
        for s in more:
            assert is_near(numbers(first), numbers(s)), f"{where}: {first} is not {s}"


def is_claim(tex: str) -> bool:
    return bool(re.search(r"=|\\approx", tex)) and not re.search(r"\\(text|le|ge|ne|dots|pm)(?![a-z])|[<>]", tex)


def distances(tex: str, angle: float) -> list[float]:
    """How far from the center a curve is in one direction: where both sides of its equation are equal."""
    left, right = (readable(s) for s in tex.split("="))

    def gap(r: float) -> float:
        place = {"r": str(r), "w": str(angle), "x": str(r * math.cos(angle)), "y": str(r * math.sin(angle))}
        (a,), (b,) = numbers(left, place), numbers(right, place)
        return (a - b).real

    steps = [0.013 + 0.41 * k for k in range(40)]
    found = []
    for low, high in itertools.pairwise(steps):
        a, b = gap(low), gap(high)
        if a * b > 0:
            continue
        for _ in range(40):
            middle = (low + high) / 2
            low, high = (middle, high) if gap(middle) * a > 0 else (low, middle)
        found.append(low)
    return found


def is_same_curve(a: str, b: str) -> bool:
    for angle in (0.4, 1.1):
        one, other = distances(a, angle), distances(b, angle)
        if not one or len(one) != len(other) or any(abs(x - y) > 1e-6 for x, y in zip(one, other)):
            return False
    return True


def check_block(block: str, where: str) -> None:
    lines, left = [], ""
    for line in rows(block):
        line = f"{left} {line}" if line.startswith("&=") else line
        left = re.split(r"=|\\approx", line)[-1]
        lines += re.split(r"\\qquad", line)
    if where.startswith(CURVES) and len(lines) > 1 and r"\qquad" not in block:
        for a, b in itertools.pairwise(lines):
            assert is_same_curve(a, b), f"{where}: {a} isn't {b}"
        return
    if r"\text" in block:  # the solutions of an equation
        return
    names = {n for line in lines for n in LETTER.findall(readable(line.replace(r"\approx", "=")))}
    if len(lines) > 1 and len(names) == 1 and not names & {"n", "z"}:
        check_triangle_block(re.sub(r"\\alpha", " a ", block).replace(r"\theta", " w "), where)
        return
    for line in lines:
        if is_claim(line):
            check_line(line, where)


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_formula_is_true(path):
    text = re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    for block in BLOCK.findall(text):
        check_block(block, path.name)
    text = re.sub(r"Read it backwards.*?\n\n|^\d+\. (Solve|For which).*$", "", BLOCK.sub("", text), flags=re.M)
    for tex in INLINE.findall(text):
        if is_claim(tex) and not re.search(r"^r = .*theta|^r = \\frac|^(z|y|x|r)\^?\d? = [\dxr]|z\^\w|z\^\{12\}|^x \+ y|^x\^2|^\\theta = |^r = a", tex):
            check_line(tex, path.name)


def test_every_equation_has_these_solutions():
    text = next(p for p in LESSONS if p.name.startswith("69")).read_text(encoding="utf-8")
    asked = re.findall(r"\*Solve \$`z\^(\d) = ([^`]+)`\$", text)
    said = [b for b in BLOCK.findall(text) if r"\text{ or }" in b]
    assert len(asked) == len(said) == 3
    for (n, w), block in zip(asked, said):
        check_solutions(block, f"roots({readable(w)}, {n})")


def check_solutions(said: str, line: str) -> None:
    ours = [numbers(readable(part.split("=")[1]))[0] for part in said.split(r"\text{ or }")]
    theirs = found_by(line)
    assert len(ours) == len(theirs) and all(min(abs(a - b) for b in theirs) < 1e-9 for a in ours), f"{line}: it's {theirs}"
    assert len({(round(v.real, 6) + 0, round(v.imag, 6) + 0) for v in ours}) == len(ours), line


def petals(line: str) -> int:
    """Count the petals: the tips of a rose are the points that are farthest from the center."""
    k, name, n = re.fullmatch(r"(\d) *(cos|sin)\((\d) *w\)", line.strip()).groups()
    tips = [(0 if name == "cos" else math.pi / 2) / int(n) + j * math.pi / int(n) for j in range(2 * int(n))]
    size = [int(k) * getattr(math, name)(int(n) * t) for t in tips]
    return len({(round(r * math.cos(t), 6) + 0, round(r * math.sin(t), 6) + 0) for r, t in zip(size, tips)})


def check_practice(key: str, problem: str, answer: str) -> None:
    asked, said = (INLINE.findall(t) for t in (problem, answer))
    first = readable(said[0]) if r"\text" not in said[0] else ""
    if key.startswith("69") and "How many **real**" in problem:
        assert first == str(sum(abs(v.imag) < 1e-9 for v in found_by("roots(64, 6)"))), problem
    elif key.startswith("69") and "sum of all solutions" in problem:
        assert abs(sum(found_by("roots(1, 7)")) - complex(first)) < 1e-9, problem
    elif "How many petals" in problem or "How long are the petals" in problem:
        line = readable(asked[0].split("=")[1])
        assert int(first) == (petals(line) if "many" in problem else int(line[0])), problem
    elif " as an equation " in problem:
        assert is_same_curve(asked[0], said[0]), problem
        assert not re.search("r|theta" if "with $`x`$" in problem else "x|y", said[0].split("=")[1]), problem
    elif LINES[key].startswith(("roots", "solve")):
        check_solutions(said[0], LINES[key])
    elif LETTER.search(first):
        assert check_answer(first, run(LINES[key]).text, "simplest") == "right", key
    else:
        found = numbers(LINES[key])
        first = re.sub(r"^(-?[\d.]+)°$", r"\1", first)
        ours = numbers(first)
        if len(ours) == 2 and len(found) == 1:  # a complex number as a point
            found = [complex(found[0].real), complex(found[0].imag)]
        digits = {"one": 1, "two": 2}.get((re.search(r"to (one|two) decimals?", problem) or [0, ""])[1])
        if digits:
            assert all(abs(p - q) <= 0.5001 * 10 ** -digits for a, b in zip(ours, found, strict=True) for p, q in ((a.real, b.real), (a.imag, b.imag))), f"{key}: it's {found}"
        else:
            assert is_near(ours, found), f"{key}: it's {found}, not {ours}"


def found_by(line: str) -> list[complex]:
    s = run(line).value
    assert isinstance(s, Solutions) and not s.rounded and s.ranges is None
    return [complex(*(evalf(p) for p in parts_of(e))) for e in s.exact] + [complex(*v) for v in s.complex]


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    body = re.sub(r"```graph.*?```", "", body, flags=re.S)
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body).groups())
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number, problem in problems.items():
        check_practice(f"{int(path.name[:2])}.{number}", problem, answers[number])


def test_every_line_is_used():
    counts = {int(p.name[:2]): len(ITEM.findall(p.read_text(encoding="utf-8").split("## Practice")[1].split(":::solution")[0])) for p in LESSONS}
    assert all(int(k.split(".")[1]) <= counts[int(k.split(".")[0])] for k in LINES)


def test_the_checks_can_fail():
    for key, problem, answer in [("57.1", "How long is $`(5, 12)`$?", "$`17`$"), ("58.3", "Its components, to two decimals?", "$`(-7.52, -2.73)`$"), ("61.4", "The angle, to one decimal?", "$`16.2^\\circ`$"),
                                 ("64.1", "What is $`r = 5`$ as an equation with $`x`$ and $`y`$?", "$`x^2 + y^2 = 5`$"), ("65.6", "How many petals does $`r = 2\\cos 4\\theta`$ have?", "$`4`$"),
                                 ("69.1", "Solve $`z^2 = i`$.", "$`z = \\frac{\\sqrt{2}}{2} + \\frac{\\sqrt{2}}{2}i`$"), ("67.6", "Where does it land?", "$`(2, -1)`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    for block in (r"\vec{a} \cdot \vec{b} = |\vec{a}| \cdot |\vec{b}| \cdot \sin\theta", r"(4, 3) \cdot (5, 12) = 4 \cdot 5 + 3 \cdot 12 = 57", r"(4, 1) + (1, 3) = (5, 3)", r"x = r\sin\theta \qquad y = r\sin\theta",
                  r"(r(\cos\theta + i\sin\theta))^n = r^n(\cos n\theta - i\sin n\theta)", r"v_x &= 20\cos 35^\circ \approx 16.37"):
        with pytest.raises(AssertionError):
            check_block(block, "57")
    with pytest.raises(AssertionError):
        check_block("r^2 &= 4r\\cos\\theta \\\\\n(x - 2)^2 + y^2 &= 5", CURVES)
    with pytest.raises(MathDomainError):
        run("unit([0, 0])")
