"""The lessons about conic sections are right: every formula, worked line and answer is worked out again.

A formula with letters is tried on real curves: points of an ellipse, a hyperbola and a parabola whose sizes are known. The lines of a
derivation have to be the same curve, so they're compared through their points. The answers come from the math tools.
"""
import itertools
import math
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.errors import MathError
from sparkquill.mathkit import run
from sparkquill.mathkit.syntax import parse, to_text

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, PRECALCULUS, rows
from .test_vector_lessons import check_rounding, is_near, numbers, readable

LESSONS = [p for p in PRECALCULUS if int(p.name[:2]) <= 13]
#: How each practice problem is solved: a line for the math tools, or first what to look up. "focus: x^2 = 20y" is the focus of that curve,
#: "standard:" is its standard form, "same:" any equation of the same curve, "kind:" what it is, "meet:" where curves meet, "on:" yes or no.
LINES = {
    "0.1": "on: 4^2 + (-3)^2 = 25", "0.2": "on: 4*2^2 + 9*1^2 = 36", "0.3": "sqrt(100)", "0.4": "sqrt(100/4)", "0.5": "sqrt(5^2 - 9)", "0.6": "sqrt(1 + 2^2)", "0.7": "kind: y = x^2", "0.8": "kind: x^2 + 2y^2 = 1",
    "1.1": "center: x^2 + y^2 - 10x + 6y = 2", "1.2": "radius: x^2 + y^2 - 10x + 6y = 2", "1.3": "radius: x^2 + y^2 + 4x = 0", "1.4": "center: 3x^2 + 3y^2 - 6x + 24y = 0", "1.5": "radius: x^2 + y^2 - 2x - 2y = 1", "1.6": "4^2 + 3^2",
    "1.7": "count: x^2 + y^2 + 2x + 4y + 9 = 0", "1.8": "hypot(10, 24)/2", "1.9": "same: (x + 1)^2 + (y - 4)^2 = 9",
    "2.1": "focus: x^2 = 20y", "2.2": "directrix: x^2 = 20y", "2.3": "focus: y = 1/16*x^2", "2.4": "focus: y^2 = -4x", "2.5": "1/(4*3)", "2.6": "standard: (0, -5), y = 5", "2.7": "standard: (2, 0), x = -2", "2.8": "2sqrt(6*6/4)",
    "2.9": "dist((sqrt(56), 7), (0, 2))",
    "3.1": "vertex: (x + 4)^2 = 12(y - 1)", "3.2": "focus: (x + 4)^2 = 12(y - 1)", "3.3": "vertex: x^2 + 10x - 2y + 21 = 0", "3.4": "focus: y^2 - 4y - 8x + 20 = 0", "3.5": "directrix: (y - 3)^2 = -16(x - 1)", "3.6": "focus: y = x^2 - 4x + 7",
    "3.7": "standard: (0, 2), y = 6", "3.8": "standard: y = 3*((x + 2)/6)^2", "3.9": "standard: (5, 3), x = -1",
    "4.1": "60/4", "4.2": "60^2/(4*20)", "4.3": "6^2/(4*3)", "4.4": "50^2/(4*25)", "4.5": "80*(100/200)^2", "4.6": "8 - 8*(4/8)^2", "4.7": "50^2/(4*50)", "4.8": "10 - 5^2/8 + dist((5, 5^2/8), (0, 2))",
    "5.1": "long axis: x^2/49 + y^2/16 = 1", "5.2": "short axis: x^2/49 + y^2/16 = 1", "5.3": "sqrt(100 - 36)", "5.4": "sqrt(25)", "5.5": "standard: 9x^2 + 16y^2 = 144", "5.6": "standard: 25x^2 + 36y^2 = 900", "5.7": "standard: (3, 0), x = 25/3, 3/5",
    "5.8": "sqrt(5^2 - 3^2)", "5.9": "dist((0, 5), (12, 0))",
    "6.1": "eccentricity: x^2/25 + y^2/16 = 1", "6.2": "sqrt(289 - 64)", "6.3": "center: (x + 3)^2/4 + (y - 6)^2/9 = 1", "6.4": "0.6*20/2", "6.5": "2sqrt(10^2 - 6^2)", "6.6": "standard: x^2 + 4y^2 - 6x + 8y + 9 = 0", "6.7": "pi*sqrt(36)*sqrt(4)",
    "6.9": "standard: (7, 2), x = 4 + 25/3, 3/5",
    "7.1": "20*(1 - 0.9)", "7.2": "20*(1 + 0.9)", "7.3": "(12000 - 8000)/(12000 + 8000)", "7.4": "227.9*(1 - 0.0934)", "7.5": "227.9*(1 + 0.0934)", "7.6": "2sqrt(25^2 - 15^2)", "7.7": "2dist((0, 15), (20, 0))", "7.8": "sqrt(13^2 - 12^2)",
    "7.9": "(405500 - 363300)/(405500 + 363300)",
    "8.1": "vertices: x^2/36 - y^2/64 = 1", "8.2": "foci: x^2/36 - y^2/64 = 1", "8.3": "sqrt(64)/sqrt(36)", "8.4": "foci: y^2/144 - x^2/25 = 1", "8.5": "sqrt(4)/sqrt(25)", "8.6": "standard: 9x^2 - 4y^2 = 36", "8.7": "2sqrt(16)",
    "8.8": "standard: (5, 0), x = 9/5, 5/3", "8.9": "2sqrt(49)",
    "9.1": "center: (y - 5)^2/9 - (x + 1)^2/4 = 1", "9.2": "vertices: (y - 5)^2/9 - (x + 1)^2/4 = 1", "9.3": "standard: x^2 - y^2 - 4x + 6y = 9", "9.4": "foci: (x - 2)^2/9 - (y - 1)^2/16 = 1", "9.5": "eccentricity: x^2/144 - y^2/25 = 1",
    "9.6": "600/2", "9.7": "sqrt(500^2 - 300^2)", "9.8": "3*340", "9.9": "standard: (5, 0), x = 9/5, 5/3",
    "10.1": "kind: 5x^2 + 5y^2 = 20x", "10.2": "kind: 4y^2 = x^2 + 8y", "10.3": "kind: x^2 + 6x = 2y", "10.4": "kind: 7x^2 + 2y^2 - 14x = 1", "10.5": "kind: 3 - y^2 = 2x^2", "10.6": "kind: x^2 + y^2 - 4x + 2y + 5 = 0",
    "10.7": "center: 9x^2 + y^2 + 36x - 2y + 28 = 0", "10.8": "vertex: y^2 - 8y - 3x + 10 = 0", "10.9": "kind: x^2 - y^2 + 4x + 4 = 0",
    "11.1": "kind: (0, 0), x = 5, 1", "11.2": "kind: (0, 0), x = -6, 2/3", "11.3": "kind: (0, 0), y = 4/3, 3", "11.4": "eccentricity: (0, 0), x = 5/2, 4/5", "11.5": "10/(4 + 1)", "11.6": "long axis: (0, 0), x = -12, 1/3", "11.7": "standard: (4, 0), x = 1, 2",
    "11.8": "directrices: x^2/25 + y^2/9 = 1", "11.9": "2/3*9/(1 + 2/3*cos(90°))",
    "12.1": "meet: y = x, x^2 + y^2 = 18", "12.2": "meet: y = 2x, y = x^2 - 3", "12.3": "count: y = 7, x^2/4 + y^2/36 = 1", "12.4": "meet: x^2 + y^2 = 13, x^2 - y^2 = 5", "12.5": "meet: x + y = 7, x^2 + y^2 = 25", "12.6": "sqrt(64/4)",
    "12.7": "meet: x^2 + y^2 = 20, y = x^2", "12.8": "12", "12.9": "meet: x^2 + y^2 = 9, (x - 5)^2 + y^2 = 16",
    "13.1": "kind: x*y = 5", "13.2": "kind: x^2 + 4x*y + 4y^2 - 3x = 0", "13.3": "kind: 3x^2 - 2x*y + 2y^2 = 8", "13.4": "kind: x^2 + 5x*y + 2y^2 = 1", "13.5": "dist((0, 0), (sqrt(8), sqrt(8)))", "13.6": "turned by: 2x^2 + 3x*y + 2y^2 = 7",
    "13.7": "standard: x*y = 3", "13.8": "long axis: x^2 + x*y + y^2 = 3", "13.9": "tan(2atan(1/3))",
}
#: Worked examples of the text: the equation, a part of its curve, and what the lesson says about it.
WORKED = {
    1: [("x^2 + y^2 + 8x - 2y - 8 = 0", "center", "(-4, 1)"), ("x^2 + y^2 - 6x - 8y = 0", "center", "(3, 4)")],
    2: [("x^2 = 12y", "focus", "(0, 3)"), ("x^2 = 12y", "directrix", "y = -3"), ("y = 2x^2", "focus", "(0, \\frac{1}{8})"), ("x^2 = -8y", "focus", "(0, -2)")],
    3: [("(x - 2)^2 = 8(y + 1)", "focus", "(2, 1)"), ("(x - 2)^2 = 8(y + 1)", "directrix", "y = -3"), ("x^2 - 6x - 4y + 1 = 0", "focus", "(3, -1)"), ("y^2 + 2y + 12x + 25 = 0", "focus", "(-5, -1)"), ("y^2 + 2y + 12x + 25 = 0", "directrix", "x = 1"),
        ("(x - 3)^2 = 8(y - 3)", "focus", "(3, 5)"), ("(x - 3)^2 = 8(y - 3)", "directrix", "y = 1")],
    5: [("\\frac{x^2}{25} + \\frac{y^2}{9} = 1", "vertices", "(5, 0)"), ("\\frac{x^2}{25} + \\frac{y^2}{9} = 1", "foci", "(4, 0)")],
    6: [("\\frac{x^2}{9} + \\frac{y^2}{25} = 1", "foci", "(0, 4)"), ("4x^2 + 9y^2 - 16x + 18y = 11", "vertices", "(5, -1)"), ("\\frac{x^2}{169} + \\frac{y^2}{144} = 1", "eccentricity", "e = \\frac{5}{13}")],
    8: [("\\frac{x^2}{16} - \\frac{y^2}{9} = 1", "foci", "(5, 0)")],
    9: [("4x^2 - y^2 - 24x - 4y + 16 = 0", "center", "(3, -2)"), ("4x^2 - y^2 - 24x - 4y + 16 = 0", "vertices", "(5, -2)"), ("\\frac{x^2}{16} - \\frac{y^2}{9} = 1", "eccentricity", "e = \\frac{5}{4}")],
    10: [("x^2 - 9y^2 + 2x + 54y = 89", "center", "(-1, 3)"), ("x^2 - 9y^2 + 2x + 54y = 89", "vertices", "(-4, 3)")],
}
LETTER = re.compile(r"(?<![A-Za-z])(?!i(?![A-Za-z]))[A-Za-z](?![A-Za-z])")


def line_of(tex: str) -> str:
    """One side of an equation, with a star between letters that stand next to each other."""
    tex = re.sub(r"(?<![A-Za-z\\{])([4]?)([A-F])([xy]|[AC](?![a-z]))(?![a-z])", r"\1 \2 \3", tex.replace(r"\text{nearest}", " N ").replace(r"\text{farthest}", " M "))
    before = None
    while before != tex:
        before = tex
        tex = re.sub(r"(?<![A-Za-z\\])([a-hkpruvxy])([a-hkpruvxy])(?![a-z])", r"\1 \2", re.sub(r"(?<![A-Za-z\\])([a-hkpruvxy])([a-hkpruvxy])(?=[a-hkpruvxy](?![a-z]))", r"\1 \2", tex))
    tex = re.sub(r"(?<![A-Za-z\\])([a-hkpr])\\(sin|cos|sqrt|pi)", r"\1 \\\2", tex)
    return readable(tex).replace("w w", "w")


def split(block: str) -> list[str]:
    """The equations of a block, one by one."""
    out, left = [], ""
    for line in rows(block):
        line = f"{left} {line}" if line.lstrip().startswith(("=", "&=")) else line
        left = re.split(r"=|\\approx", line)[-1]
        out += [part.replace("&", "").strip() for part in line.split(r"\qquad")]
    return out


def worlds() -> dict[str, list[dict[str, float]]]:
    """Points on curves whose sizes are known, and lines and numbers that go with them."""
    out: dict[str, list[dict[str, float]]] = {}
    turns = (0.5, 1.1, 2.3, 4.0)
    for name, h, k in (("", 0, 0), (" moved", 1.5, -2)):
        both = {"h": h, "k": k}
        out["ellipse" + name] = [{**both, "a": 5, "b": 3, "c": 4, "e": 0.8, "A": 15 * math.pi, "N": 1, "M": 9, "x": h + 5 * math.cos(t), "y": k + 3 * math.sin(t)} for t in turns]
        out["hyperbola" + name] = [{**both, "a": 4, "b": 3, "c": 5, "e": 1.25, "x": h + 4 / math.cos(t), "y": k + 3 * math.tan(t)} for t in turns]
        out["upright hyperbola" + name] = [{**both, "a": 3, "b": 4, "c": 5, "e": 5 / 3, "x": h + 4 * math.tan(t), "y": k + 3 / math.cos(t)} for t in turns]
        out["parabola" + name] = [{**both, "p": 1.5, "x": h + 3 * t, "y": k + 1.5 * t * t} for t in turns]
        out["parabola on its side" + name] = [{**both, "p": 1.5, "y": k + 3 * t, "x": h + 1.5 * t * t} for t in turns]
    for way in (1, -1):
        out[f"asymptote {way}"] = [{"a": 4, "b": 3, "x": t, "y": way * 3 / 4 * t} for t in turns]
    out["upper half of a hyperbola"] = [{"a": 4, "b": 3, "x": 4 / math.cos(t), "y": 3 * math.tan(t)} for t in (0.3, 0.8, 1.2)]
    out["polar"] = [{"e": 0.6, "d": 5, "w": t, "r": 3 / (1 + 0.6 * math.cos(t))} for t in turns]
    out["turned by 45°"] = [{"u": t, "v": 0.7 - t, "x": (2 * t - 0.7) / math.sqrt(2), "y": 0.7 / math.sqrt(2)} for t in turns]
    out["turned axes"] = [{"A": a, "B": b, "C": 2, "w": math.atan2(b, a - 2) / 2} for a, b in ((5, 4), (3, -7), (1, 2))]
    return out


WORLDS = worlds()


def sides(tex: str) -> list[str]:
    return [line_of(s) for s in tex.split("=") if s.strip()]


def is_true_in(tex: str, places: list[dict[str, float]]) -> bool:
    found = [[numbers(s, {k: str(v) for k, v in p.items()}) for s in sides(tex)] for p in places]
    return all(len(v) == 1 and abs(v[0] - row[0][0]) < 1e-7 * max(1, abs(v[0])) for row in found for v in row)


def is_formula(tex: str) -> bool:
    """Whether the equation is true for all points of some curve whose sizes fit."""
    names = {n for s in sides(tex) for n in LETTER.findall(s)}
    return any(names <= places[0].keys() and is_true_in(tex, places) for places in WORLDS.values())


def points(tex: str, names: str = "xy") -> list[float]:
    """Where the curve of an equation crosses some rays from (0.21, 0.13)."""
    left, right = sides(tex)
    code = compile(re.sub(r"(?<=[\d)])\s*(?=[a-z(])|(?<=[xyuv])\s*(?=[xyuv(])", "*", f"{left} - ({right})").replace("^", "**").replace("* *", "**").replace("*sqrt", "*math.sqrt"), "curve", "eval")

    def gap(r: float, w: float) -> float:
        return eval(code, {"math": math, names[0]: 0.21 + r * math.cos(w), names[1]: 0.13 + r * math.sin(w)})

    found = []
    for w in (0.3, 1.2, 2.0, 2.9, 3.6, 4.4, 5.2, 6.1):
        for low, high in itertools.pairwise(0.05 * j for j in range(1, 400)):
            a = gap(low, w)
            if a * gap(high, w) > 0:
                continue
            for _ in range(40):
                middle = (low + high) / 2
                low, high = (middle, high) if gap(middle, w) * a > 0 else (low, middle)
            found.append(low)
    return found


def is_same_curve(a: str, b: str) -> bool:
    names = "uv" if re.search("[uv]", a) else "xy"
    one, other = points(a, names), points(b, names)
    return len(one) == len(other) >= 2 and all(abs(p - q) < 1e-6 for p, q in zip(one, other))


def solutions(tex: str, letter: str) -> set[float]:
    found = run(f"solve({' = '.join(sides(tex))}, {letter})").value
    return {round(v.real, 6) + 0 for e in found.exact for v in numbers(to_text(parse(str(e))))} | {round(v, 6) for v in found.rounded}


def check_block(block: str, where: str) -> None:
    lines = [t for t in split(block) if "=" in t or r"\approx" in t]
    curves, unknown = [], []
    for tex in lines:
        exact, *about = tex.split(r"\approx")
        ours = [s for s in exact.split("=") if s.strip()]
        names = {n for s in ours for n in LETTER.findall(line_of(s))}
        plain = [s for s in ours if not LETTER.search(line_of(s))]
        for a, b in itertools.pairwise(plain):
            assert is_near(numbers(line_of(a)), numbers(line_of(b))), f"{where}: {a} is not {b}"
        if about and plain:
            check_rounding(numbers(line_of(plain[-1])), line_of(about[0]), where)
        is_curve = names == {"r", "w"} or len(names) == 2 and names <= set("xyuv") and len(lines) > 1 and re.search(r"\d", tex)
        is_step = len(names) == 1 and len(lines) > 1 and not names & {"x", "y"}
        if names and not plain and not is_curve and not is_step:
            if not tex.startswith("Ax"):  # the general equation is only a form
                assert is_formula(tex), f"{where}: {tex}"
        elif names == {"r", "w"}:
            curves.append(tex)
        elif names in ({"x", "y"}, {"u", "v"}):
            curves.append(tex)
        elif len(names) == 1:
            unknown.append((tex, *names))
    if len(lines) > 1 and r"\qquad" not in block:
        for a, b in itertools.pairwise(curves):
            assert is_same_curve(a, b), f"{where}: {a} isn't {b}"
        for (a, n), (b, _) in itertools.pairwise(unknown):
            before, after = solutions(a, n), solutions(b, n)
            assert after and (before == after or where.startswith("03") and after <= before), f"{where}: {a} isn't {b}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_formula_is_true(path):
    text = re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    for block in BLOCK.findall(text):
        check_block(block, path.name)
    for tex in INLINE.findall(BLOCK.sub("", text)):
        if re.search(r"\\(ne|le|ge|text|dots)(?![a-z])|[<>]", tex) or not re.search(r"=|\\approx", tex):
            continue
        exact, *about = tex.split(r"\approx")
        plain = [line_of(s) for s in exact.split("=") if s.strip() and not LETTER.search(line_of(s))]
        for a, b in itertools.pairwise(plain):
            assert is_near(numbers(a), numbers(b)), f"{path.name}: {a} is not {b}"
        if about and plain:
            check_rounding(numbers(plain[-1]), line_of(about[0]), path.name)


def part(what: str, line: str) -> list[str]:
    """A part of a curve from the math tools, such as its foci."""
    found = dict(run(f"conic({line})").table["rows"])[what]
    return [v.split(" ≈ ")[0].rstrip("°") for v in found.split(" and ")]


def listed(text: str) -> list[complex]:
    """A number, a point, or the number in "x = 4"."""
    text = re.sub(r"^\((.*)\)$", r"[\1]", text.strip())
    return numbers(text.split("=")[-1]) if "=" in text else numbers(text)


def test_the_curve_in_polar_coordinates_is_the_same():
    text = next(p for p in LESSONS if p.name.startswith("11")).read_text(encoding="utf-8")
    first, second = r"r = \frac{6}{2 + \cos\theta}", r"r = \frac{3}{1 + \frac{1}{2}\cos\theta}"
    assert first in text and second in text
    for angle in ("0", "1", "2.5"):
        assert is_near(*(numbers(sides(t)[1], {"w": angle}) for t in (first, second)))


def test_the_worked_examples_are_right():
    for lesson, examples in WORKED.items():
        text = next(p for p in LESSONS if int(p.name[:2]) == lesson).read_text(encoding="utf-8")
        for equation, what, said in examples:
            assert f"`{equation}`" in text and (f"`{said}`" in text), (lesson, equation, said)
            assert any(is_near(listed(line_of(said)), listed(v)) for v in part(what, " = ".join(sides(equation)))), (lesson, equation, what)


def meeting(line: str) -> list[list[complex]]:
    found = run(f"solve({line})").text
    return [numbers(f"[{x}, {y}]") for x, y in re.findall(r"x = (.+?), y = (.+?)(?=\) or \(|\)$|$)", found.removeprefix("("))] if "x = " in found else []


def check_practice(key: str, problem: str, answer: str) -> None:
    said = INLINE.findall(answer)
    line = LINES[key]
    what, _, about = line.partition(": ") if re.match(r"[a-z ]+: ", line) else ("", "", line)
    if what == "on":
        assert answer.startswith("Yes" if is_near(*(numbers(s) for s in about.split("="))) else "No"), key
    elif what == "kind":
        note = run(f"conic({about})").note
        name = re.match(r"(?:An? )?(circle|ellipse|parabola|hyperbola)|The (point)|Two lines that (cross)", answer)
        assert name and next(filter(None, name.groups())) in note.split(",")[0], f"{key}: {note}"
        if "Two lines" in answer or "point" in answer:
            place = re.search(r"\((-?\d+), (-?\d+)\)", said[0])[0]
            assert place in note + run(f"conic({about})").text, key
    elif what == "count":
        found = meeting(about) if ", " in about else {"no points": []}[run(f"conic({about})").text]
        assert int(said[0]) == len(found), key
    elif what == "meet":
        ours = [listed(line_of(t)) for t in said if re.match(r"\(.*, .*\)$", t)]
        theirs = meeting(about)
        assert len(ours) == len(theirs) and all(any(is_near(a, b) for b in theirs) for a in ours), f"{key}: it's {theirs}"
    elif what in ("standard", "same"):
        ours, theirs = " = ".join(sides(said[0])), run(f"conic({about})").text
        if "u" not in theirs:
            assert run(f"conic({ours})").text == theirs, f"{key}: it's {theirs}"
        if what == "standard":
            assert to_text(parse(ours)) == to_text(parse(theirs)), f"{key}: it's {theirs}"
        else:
            assert "(" not in ours, key
    else:
        found = [listed(v) for v in part(what, about)] if what else [numbers(line)]
        first = line_of(said[0]).rstrip("°")
        digits = {"one": 1, "two": 2, "three": 3}.get((re.search(r"to (one|two|three) decimals?", problem) or [0, ""])[1])
        if digits:
            assert abs(found[0][0] - numbers(first)[0]) <= 0.5001 * 10 ** -digits, f"{key}: it's {found}"
        else:
            assert is_near(listed(first), found[-1]), f"{key}: it's {found}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number, problem in problems.items():
        key = f"{int(path.name[:2])}.{number}"
        if key == "6.8":  # which one is flatter
            first, second = (numbers(part("eccentricity", " = ".join(sides(t))[0:]) [0])[0].real for t in INLINE.findall(problem))
            assert answers[number].startswith("The first") and first > second and abs(first - math.sqrt(3) / 2) < 1e-9 and abs(second - 0.6) < 1e-9
        else:
            check_practice(key, problem, answers[number])


def test_every_line_is_used():
    counts = {int(p.name[:2]): len(ITEM.findall(p.read_text(encoding="utf-8").split("## Practice")[1].split(":::solution")[0])) for p in LESSONS}
    assert all(int(k.split(".")[1]) <= counts[int(k.split(".")[0])] for k in LINES)


def test_the_checks_can_fail():
    for key, problem, answer in [("2.1", "The focus?", "$`(0, 20)`$"), ("3.7", "Its equation?", "$`x^2 = 8(y - 4)`$"), ("5.5", "The standard form?", "$`\\frac{x^2}{9} + \\frac{y^2}{16} = 1`$"), ("7.4", "How near, to one decimal?", "$`206.7`$"),
                                 ("8.3", "The slope?", "$`\\frac{3}{4}`$"), ("10.2", "Which kind?", "An ellipse."), ("12.4", "Where?", "At $`(3, 2)`$ and $`(-3, -2)`$."), ("0.2", "Is it on the curve?", "Yes.")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    for block in ("c^2 = a^2 - 2b^2", "x^2 = 2py", r"r &= \frac{ed}{1 - e\cos\theta}", "x^2 + y^2 - 6x &= 16 \\\\\n(x - 3)^2 + y^2 &= 16", r"c = \sqrt{15^2 - 9^2} = 13", r"xy = \frac{u^2}{2} + \frac{v^2}{2}", r"\tan 2\theta = \frac{B}{A + C}"):
        with pytest.raises(AssertionError):
            check_block(block, "05")
    with pytest.raises(MathError):
        run("conic(x + y = 1)")
