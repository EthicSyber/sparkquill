"""The lessons about curves that move and points in space are right: every formula, worked line and answer is worked out again.

``texmath`` works out the TeX without SparkQuill, and the answers come from the math tools. A formula with letters is tried in worlds with
known sizes, such as a thrown ball. The lines of a derivation have to have the same solutions.
"""
import itertools
import math
import random
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.mathkit import run
from sparkquill.mathkit.expr import compile_real, expr

from .test_conic_lessons import split
from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, PRECALCULUS
from .texmath import is_near, letters, value, zeros

LESSONS = [p for p in PRECALCULUS if 14 <= int(p.name[:2]) <= 26]
#: How each practice problem is solved: a line for the math tools. "path:" are the formulas for x, y (and z), "same:" is an equation with the
#: same solutions, "yes:" and "no:" compare two numbers, and "word:" starts the answer if the line comes to the value behind the arrow.
LINES = {
    "14.1": "[2*3 + 1, 3^2 - 4]", "14.2": "[2*(-2) + 1, (-2)^2 - 4]", "14.3": "solve(2t + 1 = 0)", "14.4": "sqrt(4)", "14.5": "[(-2)^2, (-2)^3]", "14.6": "dist((10, 0), (0, 0))", "14.7": "solve(10 - 2t = 0)", "14.8": "[10 - 2*5, 3*5]", "14.9": "solve(t^2 - 4t = 5)",
    "15.1": "same: eliminate(x = t + 2, y = 3t)", "15.2": "same: eliminate(x = 2t, y = t^2 + 1)", "15.3": "same: eliminate(x = t - 1, y = 1/t)", "15.4": "same: eliminate(x = sqrt(t), y = t + 3)", "15.5": "sqrt(0)", "15.6": "same: eliminate(x = t^2, y = 2t)",
    "15.7": "same: eliminate(x = t^2 + 1, y = t^2 - 3)", "15.8": "0^2 + 1", "15.9": "same: eliminate(x = e^t, y = e^(-t))",
    "16.1": "path: 2 + (5 - 2)*t, 1 + (-3 - 1)*t", "16.2": "[2 + 3*2, 1 - 4*2]", "16.3": "dist((2, 1), (5, -3))", "16.4": "[0, 4] + 3/4*[8, -4]", "16.5": "slope((1, 4), (3, 3))", "16.6": "solve(4 - t = 0)", "16.7": "[3*2, 2 + 1]",
    "16.8": "word: solve(3t = 7 - s, t + 1 = s + 2) -> s = 1, t = 2 -> No.", "16.9": "solve(50t - 100 = 0)", "16.10": "dist((3*2, 0), (10, 4*2 - 5))",
    "17.1": "path: 4cos(t), 4sin(t)", "17.2": "[5cos(pi/2), 5sin(pi/2)]", "17.3": "same: eliminate(x = 4 + 2cos(t), y = 2sin(t))", "17.4": "same: eliminate(x = 6cos(t), y = 2sin(t))", "17.5": "period(cos(pi*t/10))", "17.6": "word: [sin(pi/2), cos(pi/2)] -> [1, 0] -> Clockwise",
    "17.7": "30 + 25", "17.8": "30 - 25cos(3*40°)", "17.9": "[10sin(6*15°), 10cos(6*15°)]", "17.10": "[3 + 2cos(pi/2), 5sin(pi/2)]",
    "18.1": "norm([12, 16])", "18.2": "16/5", "18.3": "12*16/5", "18.4": "16*1.6 - 5*1.6^2", "18.5": "same: eliminate(x = 12t, y = 16t - 5t^2)", "18.6": "sqrt(0.8/5)", "18.7": "2sqrt(0.8/5)", "18.8": "90 - 25", "18.9": "30^2*sin(90°)/10",
    "19.1": "2*30", "19.2": "2pi*30", "19.3": "[2pi - 2sin(pi), 2 - 2cos(pi)]", "19.4": "[2*pi/2 - 2sin(pi/2), 2 - 2cos(pi/2)]", "19.5": "5*2pi*0.35", "19.6": "same: eliminate(x = sin(t), y = cos(2t))", "19.7": "3*2pi/3", "19.8": "[sin(2pi/6), sin(pi/6)]", "19.9": "pi",
    "20.1": "norm([1, 2, 2])", "20.2": "dist((4, -1, 6), (6, 5, 9))", "20.3": "midpoint((2, 0, -4), (6, 3, 8))", "20.4": "dist((2, -1, 5), z = 0)", "20.5": "dist((3, 4, 12), (0, 0, 12))", "20.6": "[2, 5, 1]", "20.7": "[4, 7, 0] + [0, 0, 3]", "20.8": "norm([5, 5, 5])",
    "20.9": "word: norm([60, 60, 50]) < 100 -> true -> No.",
    "21.1": "center: (x - 2)^2 + (y + 5)^2 + z^2 = 36", "21.2": "radius: (x - 2)^2 + (y + 5)^2 + z^2 = 36", "21.3": "same: sphere((1, 0, -3), 4)", "21.4": "center: x^2 + y^2 + z^2 - 6x + 2y + 1 = 0", "21.5": "radius: x^2 + y^2 + z^2 - 6x + 2y + 1 = 0",
    "21.6": "yes: 1^2 + 2^2 + 2^2 = 9", "21.7": "sqrt(169 - 5^2)", "21.8": "midpoint((1, 1, 1), (5, 3, 5))", "21.9": "dist((1, 1, 1), (5, 3, 5))/2",
    "22.1": "dot([1, 2, 2], [4, 0, -3])", "22.2": "norm([4, 0, -3])", "22.3": "degrees(angle([1, 2, 2], [4, 0, -3]))", "22.4": "unit([1, 2, 2])", "22.5": "[3, 2, 6] - [5, -1, 0]", "22.6": "norm([-2, 3, 6])", "22.7": "solve(2*3 - k + 4 = 0)", "22.8": "degrees(angle([1, 1, 1], [1, 1, -1]))",
    "22.9": "yes: 2*1 + 1*2 - 2*2 = 0",
    "23.1": "cross([1, 0, 0], [0, 0, 1])", "23.2": "cross([2, 1, 0], [1, 3, 0])", "23.3": "cross([1, 2, 3], [2, 0, 1])", "23.4": "cross([2, 0, 1], [1, 2, 3])", "23.5": "norm(cross([2, 1, 0], [1, 3, 0]))", "23.6": "area((0, 0, 0), (1, 2, 2), (2, -2, 1))",
    "23.7": "cross([4, -2, 6], [2, -1, 3])", "23.8": "4*5*sin(30°)", "23.9": "0.25*80",
    "24.1": "normal: 3x - y + 2z = 7", "24.2": "yes: 3*1 - 2 + 2*3 = 7", "24.3": "same: plane((2, 1, 0), [1, 4, -2])", "24.4": "[0, 0, 12/6]", "24.5": "same: plane((3, 0, 0), (0, 3, 0), (0, 0, 1))", "24.6": "same: plane((1, 0, 0), (0, 2, 0), (0, 0, 4))",
    "24.7": "same: plane((0, 0, 0), [2, -1, 1])", "24.8": "yes: dot([1, 2, -1], [3, -1, 1]) = 0", "24.9": "degrees(angle([1, 1, 0], [0, 1, 1]))",
    "25.1": "path: 2 + 3t, 4t, 1", "25.2": "[2 + 3*3, 4*3, 1]", "25.3": "place: x = t, y = 1 + t, z = 2 - t, z = 0", "25.4": "place: x = 2t, y = 1 + t, z = 3, x + y - z = 4", "25.5": "none: x = 1 + 2t, y = t, z = 3, x - 2y + z = 1", "25.6": "place: x = t, y = 2t, z = 1 + t, x = 3 - s, y = s, z = 2s - 2",
    "25.7": "word: solve(t = 0, 0 = s, 0 = 1) -> no solution -> They're skew", "25.8": "word: cross([4, -2, 6], [-2, 1, -3]) -> [0, 0, 0] -> They're parallel", "25.9": "[0, 0, 10] + (35 - 10)/(60 - 10)*[30, 40, 50]",
    "26.1": "dist((1, 2, 3), 2x + 2y + z = 0)", "26.2": "dist((0, 0, 0), 2x - 3y + 6z = 14)", "26.3": "dist((3, 1, 2), z = -4)", "26.4": "dist((1, 2), 3x + 4y = 1)", "26.5": "dist((3, 0, 0), x + 2y + 2z = 9)", "26.6": "place: x = 2t, y = 2t, z = t, 2x + 2y + z = 9",
    "26.7": "norm(cross([4, 3, 0], [0, 5, 0]))/norm([4, 3, 0])", "26.8": "dist((1, 1, 1), x + 2y + 2z = 14)", "26.9": "sqrt(5^2 - dist((0, 0, 0), 2x + 2y + z = 12)^2)",
}
#: What the text says about a moving point: its formulas, and the equation of its way.
PATHS = {
    15: [("2t + 1", "t^2", r"y = \left(\frac{x - 1}{2}\right)^2 = \frac{(x - 1)^2}{4}"), ("t^2 - 2t", "t + 1", "x &= y^2 - 4y + 3"), (r"\sqrt{t}", "t - 4", "y = x^2 - 4"), ("e^t", "e^{2t}", "y = x^2"), ("t", "t^3 - t", "y = x^3 - x")],
    17: [(r"2 + 3\cos t", r"-1 + 3\sin t", r"(x - 2)^2 + (y + 1)^2 &= 9")],
    18: [("20t", "15t - 5t^2", r"\frac{3}{4}x - \frac{x^2}{80}")],
    19: [(r"\cos t", r"\cos(2t)", "y = 2x^2 - 1")],
}
#: Other claims of the text, for the math tools: (what the text says, a line, what it comes to).
CLAIMS = {
    14: [("$`(3, 4)`$", "[3^2 - 2*3, 3 + 1]", "[3, 4]")],
    16: [("$`(6, 4)`$", "solve(2t = 10 - 2s, t + 1 = s + 2)", "s = 2, t = 3"), ("$`(4, 3.5)`$", "[1 + 6/2, 2 + 3/2]", "[4, 7/2]")],
    17: [(r"$`17 - 15\cos 120^\circ = 24.5`$", "17 - 15cos(120°)", "49/2")],
    18: [(r"$`20 \cdot 3 = 60`$ meters", "20*3", "60"), ("24 meters", "8sqrt(45/5)", "24")],
    20: [(r"$`\sqrt{4 + 9 + 36} = 7`$", "dist((1, 2, 3), (3, 5, 9))", "7")],
    21: [("The center is $`(1, 0, -2)`$, and the radius is 3.", "sphere(x^2 + y^2 + z^2 - 2x + 4z = 4)", "(x - 1)^2 + y^2 + (z + 2)^2 = 9")],
    22: [(r"$`\theta \approx 17.8^\circ`$", "round(10*degrees(acos(20/21)))", "178"), ("about 54.7°", "round(10*degrees(angle([1, 1, 1], [1, 0, 0])))", "547")],
    23: [("$`(4, 2, 2)`$", "cross([-1, 2, 0], [-1, 0, 2])", "[4, 2, 2]"), (r"\frac{1}{2}\sqrt{24} = \sqrt{6}", "area((1, 0, 0), (0, 2, 0), (0, 0, 2))", "sqrt(6)")],
    24: [("6x + 3y + 2z = 6", "plane((1, 0, 0), (0, 2, 0), (0, 0, 3))", "6x + 3y + 2z = 6"), ("4x + 5y + 2z &= 19", "plane((2, 1, 3), [4, 5, 2])", "4x + 5y + 2z = 19")],
    25: [("$`(3, 4, 1)`$", "solve(x = 1 + t, y = 2t, z = 3 - t, x + y + z = 8)", "t = 2, x = 3, y = 4, z = 1"), ("$`(3, 0, 2)`$", "solve(1 + t = 5 - s, 2 - t = s - 2, t = s)", "s = 2, t = 2"),
         ("they'd be skew", "solve(1 + t = 5 - s, 2 - t = s - 1, t = s)", "no solution")],
    26: [("$`\\frac{5}{3} \\cdot 3 = 5`$", "dist((5, 4, 6), 2x + 2y + z = 9)", "5"), ("$`\\frac{15}{5} = 3`$", "norm(cross([3, 0, 4], [0, 0, 5]))/5", "3")],
}


def worlds() -> dict[str, list[dict]]:
    """Places where the letters of a formula have a meaning, and so a value."""
    pick = random.Random(4)
    r = lambda: pick.choice([-1, 1]) * pick.uniform(0.5, 4)  # noqa: E731
    out: dict[str, list[dict]] = {name: [] for name in ("circle", "ellipse", "cycloid", "throw", "sphere", "points", "plane", "arrows", "line")}
    for _ in range(4):
        h, k, m, size, a, b, t, w = r(), r(), r(), abs(r()), abs(r()), abs(r()), pick.uniform(0.3, 1.2), pick.uniform(0.3, 1.2)
        out["circle"].append({"h": h, "k": k, "r": size, "t": t, "x": h + size * math.cos(t), "y": k + size * math.sin(t)})
        out["ellipse"].append({"a": a, "b": b, "t": t, "x": a * math.cos(t), "y": b * math.sin(t)})
        out["cycloid"].append({"r": size, "t": t, "x": size * t - size * math.sin(t), "y": size - size * math.cos(t)})
        out["throw"].append({"v": a, "alpha": w, "x": a * a * 2 * math.sin(w) * math.cos(w) / 10})
        out["sphere"].append({"h": h, "k": k, "l": m, "r": size, "x": h + size * math.cos(t) * math.cos(w), "y": k + size * math.sin(t) * math.cos(w), "z": m + size * math.sin(w)})
        p, q = [r() for _ in range(3)], [r() for _ in range(3)]
        dot, across = sum(i * j for i, j in zip(p, q)), (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
        out["points"].append({**{n + "1": v for n, v in zip("xyz", p)}, **{n + "2": v for n, v in zip("xyz", q)}, "d": math.dist(p, q)})
        out["plane"].append({"a": p[0], "b": p[1], "c": p[2], "x0": q[0], "y0": q[1], "z0": q[2], "d0": m, "d": abs(dot - m) / math.hypot(*p)})
        out["arrows"].append({"a>": tuple(p), "b>": tuple(q), **{"a" + n: v for n, v in zip("xyz", p)}, **{"b" + n: v for n, v in zip("xyz", q)}, "theta": math.acos(dot / math.hypot(*p) / math.hypot(*q))})
        out["line"].append({"v>": tuple(p), "w>": tuple(q), "d": math.hypot(*(j - dot / sum(i * i for i in p) * i for i, j in zip(p, q)))})
        assert is_near(math.hypot(*across), math.hypot(*p) * math.hypot(*q) * math.sin(out["arrows"][-1]["theta"]))
    return out


WORLDS = worlds()
FREE = {"x", "y", "z", "t", "s"}


def sides(tex: str) -> list[str]:
    return [s for s in tex.replace("&", "").split("=") if s.strip()]


def is_formula(tex: str) -> bool:
    names = letters(tex)
    return any(names <= places[0].keys() and all(is_near(value(a, p), value(b, p)) for p in places for a, b in itertools.pairwise(sides(tex))) for places in WORLDS.values())


def solutions(gap, names: list[str]) -> list[list[float]]:
    """Where ``gap`` is 0 along the last letter, for a few values of the others."""
    pick = random.Random(9)
    return [zeros(lambda v, held=held: gap({**held, names[-1]: v})) for held in ({n: pick.uniform(-3, 3) for n in names[:-1]} for _ in range(8 if len(names) > 1 else 1))]


def gap_of(tex: str):
    left, right = sides(tex)[0], sides(tex)[-1]
    return lambda p: value(left, p) - value(right, p)


def is_same(one, other, names: list[str]) -> bool:
    a, b = solutions(one, names), solutions(other, names)
    return any(a) and all(len(p) == len(q) and all(abs(v - w) < 1e-4 for v, w in zip(p, q)) for p, q in zip(a, b))


def is_rounded(exact, said: str) -> bool:
    digits = len(re.search(r"\.(\d+)", said + ".")[1]) if "." in said else 0
    return abs(exact - value(said)) <= 0.5001 * 10 ** -digits


def check_block(block: str, where: str) -> None:
    lines = [t.strip().rstrip(",") for t in split(block) if "=" in t or r"\approx" in t]
    steps = []
    for tex in lines:
        exact, *about = tex.split(r"\approx")
        ours = sides(exact)
        names = letters(exact)
        if about:
            assert not letters(ours[-1]) and is_rounded(value(ours[-1]), about[0]), f"{where}: {tex}"
        same = [(a, b) for a, b in itertools.pairwise(ours) if letters(a) == letters(b) and len(a.strip()) > 1 and len(b.strip()) > 1]
        for a, b in same:  # both sides have the same letters, so they're two ways to write one thing
            if not letters(a):
                assert is_near(value(a), value(b)), f"{where}: {a} is not {b}"
            elif len(letters(a)) == 1 and letters(a) <= FREE:
                assert all(is_near(value(a, {n: v for n in letters(a)}), value(b, {n: v for n in letters(b)})) for v in (0.7, 1.9, -2.3)), f"{where}: {a} is not {b}"
        if names - FREE and not (names == {"theta"} and all(not letters(s) for s in ours[1:])) and (names - FREE) & {"h", "k", "l", "a", "b", "c", "r", "v", "alpha", "theta", "a>", "b>", "w>", "x1", "ax"} and not (names <= {"v>"} | FREE):
            assert is_formula(exact), f"{where}: {tex}"
        elif names == {"theta"}:  # a formula with numbers put in
            plain = [value(s) for s in ours[1:]]
            assert all(is_near(a, b) for a, b in itertools.pairwise(plain)), f"{where}: {tex}"
        elif names and names <= FREE and len(ours) == 2:
            steps.append(tex)
    if r"\qquad" not in block and len(steps) > 1:
        for a, b in itertools.pairwise(steps):
            assert letters(a) == letters(b), f"{where}: {a} and {b}"
            assert is_same(gap_of(a), gap_of(b), sorted(letters(a))), f"{where}: {a} isn't {b}"


def text_of(path) -> str:
    return re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_formula_is_true(path):
    text = text_of(path)
    for block in BLOCK.findall(text):
        check_block(block, path.name)
    for tex in INLINE.findall(BLOCK.sub("", text)):
        if re.search(r"\\(ne|le|ge|text|dots)(?![a-z])|[<>]|\.\.\.", tex) or not re.search(r"=|\\approx", tex):
            continue
        exact, *about = tex.split(r"\approx")
        plain = [s for s in sides(exact) if not letters(s)]
        if tex != "4 = 1":  # the lesson says that this one is wrong
            assert all(is_near(value(a), value(b)) for a, b in itertools.pairwise(plain)), f"{path.name}: {tex}"
        if about and plain:
            assert is_rounded(value(plain[-1]), about[0]), f"{path.name}: {tex}"


def test_the_clock_is_stopped_right():
    for lesson, paths in PATHS.items():
        text = next(p for p in LESSONS if int(p.name[:2]) == lesson).read_text(encoding="utf-8")
        for x, y, equation in paths:
            assert f"x = {x}" in text and f"y = {y}" in text and equation in text, (lesson, x, y, equation)
            equation = equation if "=" in equation else "y = " + equation
            for t in (0.3, 1.1, 2.7):
                place = {"x": value(x, {"t": t}), "y": value(y, {"t": t})}
                assert all(is_near(value(a, place), value(b, place)) for a, b in itertools.pairwise(sides(equation))), (lesson, equation)


def test_the_claims_of_the_text_are_right():
    for lesson, claims in CLAIMS.items():
        text = next(p for p in LESSONS if int(p.name[:2]) == lesson).read_text(encoding="utf-8")
        for said, line, answer in claims:
            assert said in text and run(line).text == answer, (lesson, said, run(line).text)


def test_table_of_the_ladybug():
    rows = re.findall(r"^\| (\d) \| (-?\d+) \| (-?\d+) \|$", next(p for p in LESSONS if p.name.startswith("14")).read_text(encoding="utf-8"), flags=re.M)
    assert len(rows) == 5 and all((int(x), int(y)) == (int(t) ** 2 - 2 * int(t), int(t) + 1) for t, x, y in rows)


def found_by(line: str):
    """One number, or a tuple for a point, from the math tools."""
    shown = re.sub(r"^\w = ", "", run(line).text)
    parts = shown[1:-1].split(", ") if shown[0] in "[(" else [shown]
    out = tuple(float(run(f"decimal({p}, 15)").text) for p in parts)
    return out if len(out) > 1 else out[0]


def check_practice(key: str, problem: str, answer: str) -> None:
    said = INLINE.findall(answer)
    line = LINES[key]
    what, _, about = line.partition(": ") if re.match(r"[a-z]+: ", line) else ("", "", line)
    if what in ("yes", "no"):
        left, right = about.split(" = ")
        assert is_near(found_by(left), found_by(right)) == (what == "yes") and answer.startswith(what.title()), key
    elif what == "word":
        tool, comes_to, start = about.split(" -> ")
        assert run(tool).text == comes_to and answer.startswith(start), f"{key}: {run(tool).text}"
    elif what == "path":
        ours, theirs = [s.split("=")[1] for s in said[0].split(", ")], [compile_real(expr(s)) for s in about.split(", ")]
        assert len(ours) == len(theirs) and all(is_near(value(a, {"t": t}), b({"t": t})) for a, b in zip(ours, theirs) for t in (0, 1, 2.3)), key
    elif what == "same":
        left, right = (compile_real(expr(s)) for s in run(about).text.split(" = "))
        names = sorted(letters(said[0]))
        assert is_same(gap_of(said[0]), lambda p: left(p) - right(p), names), f"{key}: it's {run(about).text}"
        assert "." not in said[0], key
    elif what in ("center", "radius", "normal"):
        table = dict(run(f"{'plane' if what == 'normal' else 'sphere'}({about})").table["rows"])
        assert is_near(value(said[0]), found_by(table["perpendicular" if what == "normal" else what])), key
    elif what == "place":
        found = run(f"solve({about})").text
        assert is_near(value(said[0]), tuple(found_by(re.search(rf"{n} = ([^,]+)", found)[1]) for n in "xyz")), f"{key}: it's {found}"
    elif what == "none":
        assert run(f"solve({about})").text == "no solution" and said[0] == "0", key
    else:
        ours = [s.split("=")[-1] for s in said]
        digits = {"one": 1}.get((re.search(r"to (one) decimal", problem) or [0, ""])[1])
        if digits:
            assert abs(value(ours[0].replace(r"^\circ", "")) - found_by(line)) <= 0.5001 * 10 ** -digits, f"{key}: it's {found_by(line)}"
        elif " or " in run(line).text:
            assert {round(value(s), 6) for s in ours[:2]} == {float(v.split(" = ")[1]) for v in run(line).text.split(" or ")}, key
        else:
            assert is_near(value(ours[0].replace(r"^\circ", "")), found_by(line)), f"{key}: it's {found_by(line)}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, body = parse_front_matter(path.read_text(encoding="utf-8"))
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(re.sub(r"```graph.*?```", "", body, flags=re.S)).groups())
    assert problems.keys() == answers.keys() and len(problems) >= 7
    for number, problem in problems.items():
        check_practice(f"{int(path.name[:2])}.{number}", problem, answers[number])


def test_every_line_is_used():
    counts = {int(p.name[:2]): len(ITEM.findall(p.read_text(encoding="utf-8").split("## Practice")[1].split(":::solution")[0])) for p in LESSONS}
    assert len(LINES) == sum(counts.values())


def test_the_checks_can_fail():
    for key, problem, answer in [("14.1", "Where?", "$`(7, 6)`$"), ("14.9", "When?", "$`t = 5`$ and $`t = 1`$"), ("15.2", "The equation?", r"$`y = \frac{x^2}{2} + 1`$"), ("16.1", "The path?", "$`x = 2 + 3t, y = 1 + 4t`$"), ("20.9", "Does it fit?", "Yes."),
                                 ("21.4", "The center?", "$`(3, 1, 0)`$"), ("22.3", "The angle, to one decimal?", r"$`97.6^\circ`$"), ("24.3", "The plane?", "$`x + 4y + 2z = 6`$"), ("25.3", "Where?", "$`(2, 2, 0)`$"), ("26.9", "The radius?", "$`4`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    for block in (r"x = h + r\sin t", r"\cos\theta = \frac{\vec{a} \cdot \vec{b}}{|\vec{a}|}", r"\vec{b} \times \vec{a} = \vec{a} \times \vec{b}", r"x^2 + y^2 + 3^2 &= 25 \\" "\n" r"x^2 + y^2 &= 15", r"t^2 - 2t &= 0 \\" "\n" "t(t + 2) &= 0",
                  r"\sqrt{6^2 + 3^2} \approx 6.8", r"d = \frac{|\vec{v} \times \vec{w}|}{|\vec{w}|}", r"4(x - 2) + 5(y - 1) + 2(z - 3) &= 0 \\" "\n" "4x + 5y + 2z &= 18"):
        with pytest.raises(AssertionError):
            check_block(block, "test")
