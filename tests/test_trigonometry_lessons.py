"""The lessons about trigonometry are right: every formula and every answer is worked out again.

A formula with letters is tried with several angles, in all four quadrants. A formula such as ``\\sin \\theta = \\frac{3}{5}`` is a
fact about one angle, so only what follows from it is checked. What no program can check is in :data:`BY_HAND`.
"""
import math
import re

import pytest

from sparkquill.academy import parse_front_matter
from sparkquill.errors import MathError
from sparkquill.mathkit import check_answer, run

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, TRIGONOMETRY, rows

#: Practice answers that were checked by a person: the number of the lesson, and of the problem.
BY_HAND = {"32.8", "4.9", "8.10", "10.10", "21.10"}
#: Questions in words: a line for the math tools that gives the answer.
LINES = {
    "0.6": "6*sin(60°)", "0.7": "20*sin(45°)", "0.8": "20", "0.9": "5/sin(30°)", "0.10": "reference(150°)",
    "1.7": "coterminal(250°) - 360°", "1.10": "-360°*40/60", "2.8": "degrees(3)", "2.9": "coterminal(11pi/4)", "2.10": "1 < 60°",
    "3.1": "5*3", "3.2": "12*pi/4", "3.3": "9*80°", "3.4": "4^2*1.5/2", "3.5": "6^2*(2pi/3)/2", "3.6": "14/4", "3.7": "5pi/(5pi/6)", "3.8": "2*25/5^2", "3.9": "15^2*pi/8", "3.10": "3*2pi*20/60",
    "4.10": "14 + 12*sin(270°)", "6.10": "sin(205°)", "8.5": "pi/2", "9.8": "sin(180°)", "11.8": "180° - 115°", "11.9": "90° - 32°",
    "12.1": "45*2pi/60", "12.2": "2pi/5", "12.3": "2*7", "12.4": "30*2pi/10", "12.5": "24/0.3", "12.6": "5*120/15", "12.7": "2pi*25/60", "12.8": "2pi/(pi/6)", "12.9": "round(6378*2pi/24)", "12.10": "sin(5pi/3)",
    "13.5": "3pi", "13.6": "5pi/2", "13.7": "12pi/(2pi)", "13.8": "4pi/pi + 1", "13.9": "round(sin(-1), 2)", "13.10": "round(sin(1 + 2pi), 2)",
    "14.4": "3pi/2", "14.5": "3pi", "14.8": "round(cos(-1), 2)", "14.9": "3pi/2 - pi", "14.10": "2*3",
    "15.7": "(20 - 8)/2", "15.8": "y = (5 - 9)/2", "16.6": "2pi/(2pi/7)", "16.7": "2pi/10", "16.8": "2pi/(8pi)", "16.9": "2pi/period(sin(6x))", "16.10": "x = period(sin(3x))/4",
    "18.2": "[pi/3, 4sin(3*pi/3 - pi) - 2]", "18.3": "period(4sin(3x - pi) - 2)/4", "18.4": "[pi/3 + pi/6, 4sin(3pi/2 - pi) - 2]", "18.7": "x = period(2cos(pi*x/3) + 5)/2",
    "19.1": "y = (9 + 1)/2", "19.2": "(9 - 1)/2", "19.3": "2(6 - 2)", "19.4": "2pi/8", "19.6": "2pi/pi", "19.7": "4(6 - 5)", "19.10": "4cos(pi/4*(4 - 2)) + 5",
    "20.9": "3pi/pi + 1", "20.10": "round(tan(1 + pi), 2)", "21.9": "4sec(0)",
    "22.1": "y = (1 + 4)/2", "22.2": "(4 - 1)/2", "22.4": "1.5cos(2pi/3) + 2.5", "22.5": "2(15 - 3)", "22.7": "14cos(pi/12*(9 - 15)) + 24", "22.8": "14cos(pi/12*(11 - 15)) + 24", "22.9": "2cos(pi/6*(7 - 3)) + 5", "22.10": "27 - 25cos(2pi/8*2)",
    "24.9": "cos(120°) - 2cos(60°)", "24.10": "1", "27.8": "3/5*12/13 + 4/5*5/13", "28.8": "3/5*12/13 + 4/5*5/13", "28.9": "4/5*12/13 - 3/5*5/13", "29.3": "(2 + 3)/(1 - 2*3)", "29.4": "(1/2 + 1/3)/(1 - 1/2*1/3)",
    "29.5": "(5 - 2)/(1 + 5*2)", "29.8": "-atan((2 + 3)/(1 - 2*3))", "29.9": "90°", "31.1": "(1 - 1/8)/2", "31.2": "(1 - 1/5)/2", "31.6": "period(jointrig(cos(x)^2))", "31.7": "amplitude(jointrig(6sin(x)^2))", "31.8": "midline(jointrig(6sin(x)^2))",
    "32.3": "sqrt((1 - 7/25)/2)", "32.4": "sqrt((1 + 7/25)/2)", "32.5": "sqrt((1 + 1/8)/2)", "32.6": "-sqrt((1 - 1/8)/2)", "32.7": "(4/5)/(1 - 3/5)", "33.8": "306 - 300", "33.9": "440 - 3",
    "35.7": "1", "35.8": "asin(1)", "35.9": "1/2", "36.9": "atan(sqrt(3)) + pi", "44.8": "amplitude(8sin(x) + 6cos(x))", "46.1": "3cos(pi/6*4) + 8", "46.2": "3", "46.4": "14 - 10", "46.5": "15/pi*acos(-1/2)", "46.6": "30 - 2*10", "46.7": "15/pi*acos(-1)",
    "46.8": "asin(20/40)/2", "46.9": "asin(1)/(100pi)",
    "47.7": "2*7", "47.8": "100sin(71°)/sin(180° - 62° - 71°)", "49.7": "sqrt(10^2 + 14^2 - 2*10*14cos(120°))", "49.8": "sqrt(30^2 + 45^2 - 2*30*45cos(40°))", "49.9": "degrees(acos(-1/2))", "50.9": "(1 + 4 - 16)/(2*1*2)",
    "51.9": "sqrt(5^2 + 6^2 - 60cos(100°))", "52.1": "7/sin(30°)/2", "52.2": "12sin(45°)", "52.3": "16sin(60°)", "52.4": "circumradius(3, 4, 5)", "52.5": "circumradius(13, 14, 15)", "52.6": "circumradius(6, 6, 6)", "52.7": "[30, 150]", "52.8": "8/(9/(3/4))", "52.9": "2*5",
    "53.7": "[30, 150]", "53.8": "6*11/2", "53.9": "triangle(120, 150, 210)", "54.1": "(90 + 180)/2", "54.2": "125 + 180", "54.3": "310 - 180", "54.4": "180 - (100 - 40)", "54.5": "sqrt(8^2 + 5^2 - 80cos(120°))", "54.6": "hypot(300, 400)",
    "54.7": "sqrt(6^2 + 7^2 - 84cos(140° - 65°))", "54.8": "12sin(300° - 270°)/sin(90°)", "54.9": "sqrt(10^2 + 10^2 - 200cos(60°))", "55.1": "45 - 30", "55.2": "100sin(30°)sin(45°)/sin(15°)", "55.3": "50sin(40°)sin(60°)/sin(20°)", "55.4": "80sin(20°)sin(35°)/sin(15°)",
    "55.5": "60tan(45°) - 60tan(30°)", "55.6": "70sin(65°)/sin(180° - 50° - 65°)", "55.7": "70sin(50°)", "55.8": "40/tan(12°)", "56.1": "sqrt(5^2 + 8^2 - 80cos(60°))", "56.2": "sqrt(5^2 + 8^2 + 80cos(60°))", "56.3": "5*8*sin(30°)", "56.4": "sqrt(2(7^2 + 9^2) - 8^2)",
    "56.5": "10*10*sin(40°)", "56.6": "5*6*6*sin(72°)/2", "56.7": "hypot(9, 12)", "56.8": "9*12/2 + triangle(13, 14, 15)", "56.9": "10*12*sin(30°)/2",
    "34.1": "amplitude(8sin(x) + 6cos(x))", "34.2": "amplitude(onewave(2sin(x) - 5cos(x)))", "34.7": "10 + sqrt(3^2 + 4^2)", "34.8": "sqrt(15^2 - 9^2)", "23.1": "1/4", "23.2": "1/50", "23.3": "1/period(sin(600pi*t))", "23.4": "2pi*100", "23.5": "440*2^2",
}
#: Waves that a problem asks for: the name, and the amplitude, period, shift, midline, highest and lowest value.
FORMULAS = {
    "15.9": "sin(x): 6, 2pi, none, y = -1, 5, -7", "15.10": "sin(x): 6, 2pi, none, y = -1, 5, -7", "18.8": "sin(2x): 5, pi, none, y = 3, 8, -2", "18.9": "cos(x): 2, 8, 1 to the right, y = 0, 2, -2",
    "19.5": "cos(x): 4, 8, 2 to the right, y = 5, 9, 1", "19.8": "cos(x): 4, 8, none, y = 6, 10, 2", "19.9": "sin(x): 3, 4pi, none, y = 0, 3, -3",
    "22.3": "cos(t): 3/2, 3, none, y = 5/2, 4, 1", "22.6": "cos(t): 14, 24, 15 to the right, y = 24, 38, 10",
}
FUNCTION = re.compile(r"\\(a?sin|a?cos|a?tan|sec|csc|cot|ln|arcsin|arccos|arctan)(?![a-z])(\^\d)?\s*")
#: A name that is defined, not calculated: s = r theta.
NAME = re.compile(r"\s*([Aabcfhknstvxyr]|w|u|d(\^2)?)\s*")
#: One function of an angle that isn't known: it has a value only where the lesson gives one.
GIVEN = re.compile(r"\s*(sin|cos|tan|sec|csc|cot)\(([^()]*(?<![a-z])[abwx](?![a-z])[^()]*|\(a\)/\(2\))\)(\^2)?\s*")
#: Equations about one angle, and names with numbers.
ABOUT_ONE = {r"\sin 2x = 2\sin x", r"\sin^2 x + \cos^2 x = 1 ", r"-1 = 1", "a + b = p", "a - b = q", r"1 + m_1 m_2 = 0", "m_1 m_2 = -1", r"\tan a \tan b = 1", r"a\sin x + b\cos x = r\sin(x + \theta)",
             r"bx = 2\pi", r"2x - \pi &= 0", r"2\pi f = 600\pi", r"\sin \theta = \cos \theta", r"\cos x = \sin 20^\circ", "x^2 + y^2 = 1", r"r_1 \omega_1 = r_2 \omega_2", r"\frac{1}{2} \cdot 25 \cdot \theta = 25",
             r"a = b\sin A", "c^2 = a^2 + b^2", "c^2 = a^2 + b^2 + ab", r"\frac{\sin x}{\tan x} = 1", r"a\sin x = b\cos x", r"3\sin x + 4\cos x = 6", r"2x = 90^\circ", r"g \approx 9.8"}
ORDINALS = ("first", "second", "third", "fourth")
#: Angles in every quadrant, with a radius, a time and an angular speed.
PLACES = [{"w": w, "u": 1.3 + w / 7, "a": 0.8 - w / 3, "b": 0.3 + w / 5, "p": 1.1 - w, "q": 2 + w / 2, "v": 3 + w, "g": 9.8, "r": 2.5, "t": 0.7, "x": 2.5 * math.cos(w), "y": 2.5 * math.sin(w)} for w in (0.4, 1.9, 3.7, 5.5, -0.9)]
#: Numbers that an inverse sine takes in.
SMALL = [{**p, "x": x} for p, x in zip(PLACES, (0.35, -0.8, 0.1, 0.92, -0.45))]
#: The first lesson about equations that you solve, and those of the unit.
SOLVING, UNIT_4 = 39, range(35, 47)
#: The lessons about triangles without a right angle.
UNIT_5 = range(47, 57)
#: Those about vectors and polar form are checked in test_vector_lessons.py.
LESSONS = [p for p in TRIGONOMETRY if int(p.name[:2]) < UNIT_5.stop]
LETTER = r"(?<![a-z]){}(?![a-z])"


def closing(text: str, start: int) -> int:
    """The place after the bracket that closes the one at ``start``."""
    depth = 0
    for k in range(start, len(text)):
        depth += {"(": 1, ")": -1}.get(text[k], 0)
        if not depth:
            return k + 1
    raise AssertionError(f"no closing bracket in {text}")


def plain(tex: str) -> str:
    """One side of an equation as a line for the math tools: theta is w, and omega is u."""
    tex = re.sub(r"\\(left|right|q?quad)(?![a-z])", "", tex).replace("&", "").replace(r"\dfrac", r"\frac")
    tex = re.sub(r"\\(sin|cos|tan)\^\{-1\}", r"\\a\1 ", tex).replace(r"\le", "<=").replace(r"\ge", ">=")
    tex = re.sub(r"\^(\\circ|\{\\circ\})", "°", tex).replace(r"\theta", " w ").replace(r"\omega", " u ")
    before = None
    while before != tex:
        before = tex
        tex = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", tex))
    tex = tex.replace(r"\pi", " pi ").replace(r"\cdot", "*").replace(r"\div", "/")
    while m := FUNCTION.search(tex):
        if opening := re.compile(r"(sqrt)?\(").match(tex, m.end()):
            end = closing(tex, opening.end() - 1)
        else:
            end = re.compile(r"[\d.]*(°|(\s*(pi|[A-Za-z])(?![A-Za-z]))*)").match(tex, m.end()).end()
        inside = tex[m.end():end].strip()
        inside = inside[1:-1] if inside.startswith("(") else inside
        assert inside, tex
        tex = f"{tex[:m.start()]} {m[1]}({inside}){m[2] or ''} {tex[end:]}"
    assert "\\" not in tex, f"no way to check {tex}"
    return re.sub(r"(?<=\d),(?=\d{3})", "", tex).strip()


def value(line: str, place: dict[str, float] | None = None) -> float:
    for name, v in (place or {}).items():
        line = re.sub(rf"(?<![A-Za-z]){name}(?![A-Za-z])", f"({v})", line)
    return float(re.sub(r"\*10\^\(?(-?\d+)\)?", r"e\1", run(f"decimal({line})").text))


def is_near(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-7 * max(1, abs(a))


def check_rounding(line: str, said: str, where: str) -> None:
    if "°" in said:  # both in degrees
        line, said = line.replace("°", ""), said.replace("°", "")
    assert abs(value(line) - float(said)) <= 0.5001 * 10 ** -len(said.strip().partition(".")[2]), f"{where}: {line} is {value(line)}, not {said}"


def linear(line: str, letter: str) -> tuple[float, float]:
    """``k*x + m`` as m and k."""
    start = value(line, {letter: 0})
    return start, value(line, {letter: 1}) - start


def points(tex: str, end: float) -> list[float]:
    """The numbers from 0 to ``end`` that make an equation true, or that a line such as ``x = pi/6 + 2pi*n`` describes."""
    found = []
    for part in tex.split(r"\text{ or }"):
        left, right = (plain(s) for s in part.split("="))
        letter = "t" if re.search(LETTER.format("t"), left) else "x"
        if re.search("sin|cos|tan|sec|csc|cot", left):
            text = run(f"solve({left} = {right}, 0 <= {letter} < {end})").text
            found += [] if text == "no solution" else [value(p.split("=")[1]) for p in text.split(" or ")]
        else:
            (start, k), (first, step) = linear(left, letter), linear(right, "n")
            found += [x for n in (range(-60, 60) if step else (0,)) if -1e-9 <= (x := (first + n * step - start) / k) < end - 1e-9]
    return sorted({round(x, 6): x for x in found}.values())


def is_same_set(a: list[float], b: list[float]) -> bool:
    return len(a) == len(b) and all(abs(x - y) < 1e-6 for x, y in zip(a, b))


def is_open(tex: str) -> bool:
    """Whether this is an equation to solve, and none that's always true."""
    sides = [plain(s) for s in tex.split("=")]
    if len(sides) != 2 or not re.search(r"(?<![a-z\\])[xtu](?![a-z])", tex) or NAME.fullmatch(sides[0]):
        return False
    return not all(is_near(*(value(s, p) for s in sides)) for p in SMALL)


def check_solving(block: str, where: str) -> None:
    """Every line of a worked equation has the same solutions as the one before."""
    before, group, name = None, [], ""
    lines = [line for line in rows(block) if "=" in line]
    end = 24 if re.search(LETTER.format("t"), re.sub(r"\\[a-z]+", " ", block)) else 2 * math.pi
    for line in [*lines, None]:
        left = line and plain(line.split("=")[0])
        if left != name or line is None or re.search("sin|cos|tan", left):
            assert before is None or not group or is_same_set(before, sorted(group)), f"{where}: {name} {before} {group}"
            before, group, name = group and sorted(group) or before, [], left
        if line:
            group += points(line, end)


def check_chain(tex: str, where: str) -> None:
    """All sides of ``a = b = c`` have the same value, whatever the angle is."""
    chain, *about = tex.split(r"\approx")
    sides = [plain(s) for s in chain.split("=")]
    if len(sides) > 1:
        sides = [s for s in sides if not NAME.fullmatch(s)]
    if any(not re.search(r"(?<![a-z])[a-z](?![a-z])", s) for s in sides):
        sides = [s for s in sides if not GIVEN.fullmatch(s)]
    if int(where[:2]) >= SOLVING and len(sides) == 2 and is_open(tex):
        assert "=" in run(f"solve({sides[0]} = {sides[1]})").text, f"{where}: {tex} has no solution"
        return
    for place in SMALL if int(where[:2]) in UNIT_4 else PLACES:
        for a, b in zip(sides, sides[1:]):
            assert is_near(value(a, place), value(b, place)), f"{where}: {a} is not {b}"
    if about and sides:
        check_rounding(sides[-1], plain(about[0]), where)


def is_claim(tex: str) -> bool:
    return bool(re.search(r"=|\\approx", tex)) and not re.search(r"\\(text|le|ge|ne|dots|pm)(?![a-z])|[<>]", tex) and tex not in ABOUT_ONE


def a_triangle(a: float, b: float, angle: float) -> dict[str, float]:
    """The sides, angles and all other letters of unit 5, for one triangle: e and f are diagonals, p and q two looks at the height h."""
    c = math.sqrt(a * a + b * b - 2 * a * b * math.cos(angle))
    alpha = math.acos((b * b + c * c - a * a) / (2 * b * c))
    s, area, h, p, q = (a + b + c) / 2, a * b * math.sin(angle) / 2, b * math.sin(alpha), 0.5, 0.8
    return {"a": a, "b": b, "c": c, "A": alpha, "B": math.pi - alpha - angle, "C": angle, "s": s, "T": area, "R": a * b * c / (4 * area), "h": h, "p": p, "q": q,
            "d": h * math.sin(q - p) / (math.sin(p) * math.sin(q)), "e": c, "f": math.sqrt(2 * (a * a + b * b) - c * c)}


KNOWN = [a_triangle(5, 7, 1.1), a_triangle(9, 4, 2.2), a_triangle(3, 8, 0.4)]
ONE_LETTER = re.compile(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])")


def apart(tex: str) -> str:
    """A side of an equation about triangles, with ``ab`` as ``a b``."""
    return plain(re.sub(r"(?<![A-Za-z\\])[abcs]{2,3}(?![A-Za-z])", lambda m: " ".join(m[0]), tex))


def check_size(line: str, said: str, where: str) -> None:
    """A rounded number, or an angle in degrees next to one that is worked out in radians."""
    if "°" in said:
        line, said = f"degrees({line})", said.replace("°", "")
    check_rounding(line, said, where)


def check_triangle_line(tex: str, where: str) -> None:
    """Sides with letters are equal in every triangle. Next to a number, they say something about one of them."""
    chain, *about = tex.split(r"\approx")
    sides = [apart(s) for s in chain.split("=") if not re.fullmatch(r"[A-D]{2} ", s)]  # the length of AB is given
    numbers = [s for s in sides if not ONE_LETTER.search(s)]
    for place in ({},) if numbers else KNOWN:
        for a, b in zip(numbers or sides, (numbers or sides)[1:]):
            assert is_near(value(a, place), value(b, place)), f"{where}: {a} is not {b}"
    if about and numbers:
        check_size(numbers[-1], plain(about[0]), where)


def check_triangle_block(block: str, where: str) -> None:
    """Every line follows from the one before: with letters only, or for the one letter that is asked for."""
    lines, left = [], ""
    for line in rows(block):
        left = line.split("=")[0] if not line.startswith("&=") else left
        lines += re.split(r"\\qquad", f"{left} {line}" if line.startswith("&=") else line)
    names = {n for line in lines for side in re.split(r"=|\\approx", line) for n in ONE_LETTER.findall(apart(side))}
    if len(lines) == 1 or len(names) > 1:
        for line in lines:
            check_triangle_line(line, where)
        return
    (name,), last = names, plain(re.split(r"=|\\approx", lines[-1])[1])

    def gap(line: str, at: float) -> float:
        a, b = (value(apart(side), {name: at}) for side in line.split("="))
        return a - b

    x, y = value(last), value(last) * 1.001
    for _ in range(30):  # the number that makes the first line true, close to the last line
        fx, fy = gap(lines[0], x), gap(lines[0], y)
        if abs(fy) < 1e-12 or fx == fy:
            break
        x, y = y, y - fy * (y - x) / (fy - fx)
    for line in lines:
        if r"\approx" in line:
            side, said = (apart(s) for s in line.split(r"\approx"))
            check_size(re.sub(LETTER.format(name), f"({y!r})", side), said, where)
        else:
            assert abs(gap(line, y)) < 1e-6, f"{where}: {line} isn't true for {name} = {y}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_formula_is_true(path):
    text = re.sub(r"^```(?!math)\w+.*?^```$", "", path.read_text(encoding="utf-8"), flags=re.S | re.M)
    text = re.sub(r"Is \$`[^`]+`\$ an identity\?|How many solutions does \$`[^`]+`\$", "", text)
    for tex in INLINE.findall(BLOCK.sub("", text)):
        if is_claim(tex):
            (check_triangle_line if int(path.name[:2]) in UNIT_5 else check_chain)(tex, path.name)


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_worked_line_follows(path):
    for block in BLOCK.findall(path.read_text(encoding="utf-8")):
        if int(path.name[:2]) in UNIT_5:
            check_triangle_block(block, path.name)
            continue
        if int(path.name[:2]) >= SOLVING and r"\\" in block and is_open(rows(block)[0]):
            check_solving(block, path.name)
            continue
        before, left = None, ""
        for line in rows(block):
            if line.startswith("&="):  # it goes on from the end of the line above
                line = f"{left} {line}"
            left = line.split("=")[-1]
            for tex in re.split(r"\\qquad", line):
                if r"\text{ or }" in tex:  # the roots of the line above
                    for root in tex.split("=")[1].split(r"\text{ or }"):
                        assert is_near(value(plain(root)) ** 2, before), f"{path.name}: {tex}"
                elif is_claim(tex):
                    check_chain(tex, path.name)
                    side = plain(tex.split(r"\approx")[0].split("=")[-1])
                    before = value(side) if not re.search(r"(?<![a-z])[a-z](?![a-z])", side) else None


def solutions(function: str, size: float) -> list[float]:
    """The angles in one full turn, in radians, with this value."""
    if function in ("sec", "csc", "cot"):
        function, size = {"sec": "cos", "csc": "sin", "cot": "tan"}[function], 1 / size
    first = getattr(math, f"a{function}")(size)
    both = (first, math.pi - first if function == "sin" else -first if function == "cos" else first + math.pi)
    found = sorted(a % (2 * math.pi) for a in both)
    return found if found[1] - found[0] > 1e-6 else found[:1]


def one_angle(problem: str, before: str) -> dict[str, float] | None:
    """The angle that a problem describes by a value and a quadrant, or by a point."""
    if "same angle as in" in problem:
        problem = before
    if m := re.search(r"goes through \$`\((-?\d+), (-?\d+)\)`\$", problem):
        return {"w": math.atan2(int(m[2]), int(m[1]))}
    m = re.search(r"\$`\\(sin|cos|tan|sec|csc|cot) \\theta = ([^`]+)`\$", problem)
    if not m:
        return None
    found = solutions(m[1], value(plain(m[2])))
    if q := re.search(r"(first|second|third|fourth) quadrant", problem):
        found = [a for a in found if ORDINALS[int(a // (math.pi / 2))] == q[1]]
        assert len(found) == 1, problem
    if both := re.search(r" and \$`\\(sin|cos|tan) \\theta = ([^`]+)`\$", problem):
        found = [a for a in found if is_near(getattr(math, both[1])(a), value(plain(both[2])))]
    return {"w": found[0]}


def upright_after(line: str, start: float) -> float:
    """The first asymptote to the right of a place."""
    where = run(f"asymptotes({line})").text.split("=")[1]
    return min(v for n in range(-20, 20) if (v := value(where, {"n": n})) > start)


def check_wave(key: str, problem: str, asked: list[str], answer: str, first: str) -> bool:
    """Problems about graphs. False when no rule fits."""
    line = next((plain(f.split("=", 1)[1]) for f in asked if f.startswith("y =")), "")
    after = float(asked[-1].split("=")[1]) if asked and re.fullmatch(r"x = -?\d+", asked[-1]) else 0
    if key in FORMULAS:
        name, numbers = FORMULAS[key].split(": ")
        rows = run(f"wave({first.split('=')[1]})")
        assert ", ".join(v for _, v in rows.table["rows"]) == numbers and f"{name[:3]}(" in rows.text and ("minus" in rows.note) == (key in ("15.10", "19.8")), f"{key}: {rows.table}"
    elif "Which is the first asymptote" in problem:
        assert is_near(value(first.split("=")[1]), upright_after(line, after)), problem
    elif m := re.search(r"What's (?:the|its) (amplitude|midline|period) of", problem):
        assert check_answer(first, run(f"{m[1]}({line})").text, "any") == "right", problem
    elif m := re.search(r"What's the (highest|lowest) value of", problem):
        assert check_answer(first, dict(run(f"wave({line})").table["rows"])[m[1]], "any") == "right", problem
    elif re.match("What is the value of|What's the value of", problem):
        assert is_near(value(line, {"x": value(plain(asked[-1].split("=")[1]))}), value(first)), problem
    elif problem.startswith("By how much is"):
        assert dict(run(f"wave({line})").table["rows"])["shift"] == f"{run(first).text} to the {re.search('to the (left|right)', problem)[1]}", problem
    elif m := re.search(r"moved to the right by (?:\$`)?([^`]+?)(?:`\$)?\. ", problem):
        assert all(is_near(value(line, {"x": x - value(plain(m[1]))}), value(first.split("=")[1], {"x": x})) for x in (0.3, 2, -4)), problem
    elif "up or down first" in problem:
        assert answer.startswith("Down" if value(line, {"x": 0.01}) < value(line, {"x": 0}) else "Up"), problem
    elif re.match("Write .* without a|Write .* as one", problem):
        assert all(is_near(value(plain(asked[0]), {"x": x}), value(first, {"x": x})) for x in (0.3, 2, -4)), problem
    else:
        return False
    return True


def check_identity(problem: str, asked: list[str], answer: str, first: str) -> bool:
    """Problems about identities. False when no rule fits."""
    line = plain(asked[0]) if asked else ""
    if problem.startswith("Is "):
        assert answer.startswith("Yes" if run(f"verify({line})").text == "true" else "No"), problem
    elif problem.startswith("Prove "):
        assert run(f"verify({line})").text == "true" and answer.count("=") >= 2, problem
    elif re.match("Simplify|Write|Which formula|What is", problem):
        assert all(is_near(value(line, p), value(first, p)) for p in PLACES), f"{problem}: it isn't {first}"
        form = "split" if re.search("without a square|as a sum", problem) else "joined" if re.search("as one (function|wave)", problem) else "simplest" if re.match("Simplify|What is", problem) else "any"
        assert check_answer(first, first, form) == "right", first
    else:
        return False
    return True


def holds(line: str, place: dict[str, float]) -> bool:
    """Whether an inequality such as ``sin(x) > 1/2`` or ``0 <= x < pi`` is true."""
    parts = re.split(r"\s*(<=|>=|<|>)\s*", line)
    numbers = [value(p, place) for p in parts[::2]]
    return all({"<": a < b - 1e-9, "<=": a <= b + 1e-9, ">": a > b + 1e-9, ">=": a >= b - 1e-9}[op] for a, op, b in zip(numbers, parts[1::2], numbers[1:]))


def check_equation(key: str, problem: str, asked: list[str], answer: str, first: str) -> bool:
    """Problems about inverse functions and equations. False when no rule fits."""
    if problem.startswith("What is"):
        assert check_answer(first, run(plain(asked[0])).text, "simplest") == "right", f"{key}: it's {run(plain(asked[0])).text}"
    elif "without trigonometry" in problem:
        assert not re.search("sin|cos|tan", first) and all(is_near(value(plain(asked[0]), p), value(first, p)) for p in SMALL), problem
    elif problem.startswith("How many solutions"):
        end = value(plain(asked[1].split("<")[-1])) if len(asked) == 2 else value(plain(asked[1])) if len(asked) > 2 else 2 * math.pi
        assert len(points(asked[0], end)) == int(first), problem
    elif re.match("Find all solutions of|Solve", problem):
        said = INLINE.findall(re.match(r"\$`[^`]+`\$( or \$`[^`]+`\$)*", answer)[0])
        end = value(plain(asked[1].split("<")[-1])) if len(asked) > 1 else 4 * math.pi
        assert len(asked) == 1 or re.match(r"0 \\le [xt] < ", asked[1]), problem
        if "=" in asked[0]:
            found = points(r"\text{ or }".join(said), end)
            assert is_same_set(found, want := points(asked[0], end)), f"{key}: it's {want}, not {found}"
            assert len(asked) == 1 or not any(re.search(LETTER.format("n"), s) for s in said), f"{key}: one stretch needs no n"
        else:
            assert run(f"solve({plain(asked[0])}{', ' + plain(asked[1]) if len(asked) > 1 else ''})").text != "no solution"
            ends = [value(p, {"n": 0}) for s in said for p in re.split("[<>]=?", plain(s)) if not re.search(LETTER.format("x"), p)]
            for x in (0, *(k * end / 97 for k in range(1, 97)), *(e for e in ends if 0 <= e < end)):
                is_said = any(holds(plain(s), {"x": x, "n": n}) for s in said for n in ((-1, 0, 1, 2, 3) if len(asked) == 1 else (0,)))
                has_value = "tan" not in asked[0] or abs(math.cos(x)) > 1e-6
                assert is_said == (has_value and holds(plain(asked[0]), {"x": x})), f"{key}: {x}"
    else:
        return False
    return True


def check_triangle(key: str, problem: str, asked: list[str], answer: str) -> bool:
    """Problems about any triangle: the three parts that are given lead to the one that is asked for. False when no rule fits."""
    said = [value(plain(s).replace("°", "")) for s in INLINE.findall(re.match(r"(\$`[^`]+`\$( or )?)*", answer)[0])]
    is_exact = "exact" in problem or "sqrt" in answer.split("`$")[0] or "frac" in answer.split("`$")[0]
    digits = 6 if is_exact else 0 if "whole number" in problem else 1 if "circ" in answer.split("`$")[0] else 2
    parts = [f"{m[1]} = {plain(m[2])}" for s in asked if (m := re.fullmatch(r"([abcABC]) = (.+)", s))]
    if key in LINES:
        found = [value(p) for p in LINES[key].strip("[]").split(", ")] if LINES[key][0] == "[" else [value(LINES[key])]
    elif m := re.fullmatch(r"A triangle has the sides (\d+), (\d+) and (\d+)\. Is it acute, right or obtuse\?", problem):
        assert f"The triangle is {answer.split(',')[0].lower()}." in run(f"triangle({', '.join(m.groups())})").note, problem
        return True
    elif len(parts) != 3:
        return False
    else:
        try:
            table = run(f"triangle({', '.join(parts)})").table
        except MathError as error:
            assert "There is no such triangle" in error.message, problem
            table = {"head": ["part"], "rows": []}
        sizes = {row[0]: [float(v.replace("°", "")) for v in row[1:]] for row in table["rows"]}
        if problem.startswith("How many triangles"):
            found = [len(table["head"]) - 1]
        elif "smallest angle" in problem:
            found = [min(sizes[name][0] for name in "ABC")]
        elif m := re.search(r"How (?:long|large) (?:is|can) \$`([abcABC])`\$( be)?\?", problem):
            found = sizes[m[1]]
            assert (len(found) == 2) == bool(m[2]), f"{key}: {len(found)} triangles"
        elif "What is its area?" in problem:
            found = [run(f"triangle({', '.join(parts)})").value] if "area" not in sizes else sizes["area"]
            found = [v if isinstance(v, float) else value(run(f"triangle({', '.join(parts)})").text) for v in found]
        else:
            return False
    assert len(said) == len(found), f"{key}: it's {found}"
    for a, b in zip(sorted(said), sorted(found)):
        assert abs(a - b) <= 0.5001 * 10 ** -digits and round(a, digits) == a or is_exact and is_near(a, b), f"{key}: it's {found}, not {said}"
    return True


def check_practice(key: str, problem: str, answer: str, before: str = "") -> bool:
    """Work out one practice problem. False when no rule fits."""
    asked, said = ([f.split(r"\approx")[0] for f in INLINE.findall(t)] for t in (problem, answer))
    if int(key.split(".")[0]) in UNIT_5:
        return check_triangle(key, problem, asked, answer)
    first = plain(said[0]) if said and r"\text" not in said[0] else ""
    if key in LINES:
        found = run(LINES[key])
        if LINES[key][0] == "[":  # a point
            first = f"[{first[1:-1]}]"
        if key == "2.10":
            assert found.text == "true" and answer.startswith("60°"), problem
        elif key == "9.8":
            assert found.text == "0" and answer.startswith("No"), problem
        elif key in ("2.8", "6.10"):
            check_rounding(found.text, first, problem)
        else:
            assert check_answer(first, found.text, "any") == "right", f"{key}: it's {found.text}, not {first}"
        return True
    if int(key.split(".")[0]) in range(13, 24):
        return check_wave(key, problem, asked, answer, first)
    if int(key.split(".")[0]) in range(24, 35) and r"\theta" not in problem:
        return check_identity(problem, asked, answer, first)
    if int(key.split(".")[0]) in UNIT_4:
        return check_equation(key, problem, asked, answer, first)
    words = re.match(r"(?:The )?(first|second|third|fourth)\b", answer, re.I)
    if words and "is $`\\theta`$" in problem:  # two signs lead to a quadrant
        signs = {m[1]: m[2] for m in re.finditer(r"\\(sin|cos|tan) \\theta`\$ is (positive|negative)", problem)}
        fits = [ORDINALS[q] for q in range(4) if all((getattr(math, f)(q * math.pi / 2 + 0.7) > 0) == (s == "positive") for f, s in signs.items())]
        assert len(signs) == 2 and fits == [words[1].lower()], problem
        return True
    if words:
        assert ORDINALS[int(run(f"quadrant({plain(asked[0])})").text) - 1] == words[1].lower(), problem
        return True
    if problem.endswith("positive or negative?"):
        assert answer.startswith("Positive" if value(plain(asked[0])) > 0 else "Negative"), problem
        return True
    if problem.endswith("coterminal?") and problem.startswith("Are"):
        a, b = (run(f"coterminal({plain(f)})").text for f in asked)
        assert answer.startswith("Yes" if a == b else "No"), problem
        return True
    if problem.startswith("For which"):
        function, size = re.fullmatch(r"\\(\w+) \\theta = (.+)", asked[-1]).groups()
        found = [value(plain(part.split("=")[1])) for part in said[0].split(r"\text{ or }")]
        assert len(found) == len(want := solutions(function, value(plain(size)))) and all(map(is_near, sorted(found), want)), f"{problem}: it's {want}"
        return True
    if re.match(r"\$`[^`]+`\$(, in radians)?$", problem) and int(key.split(".")[0]) in (1, 2, 6):
        tool = {"1": "coterminal", "6": "reference"}.get(key.split(".")[0], "")
        want = f"{tool}({plain(asked[0])})"
        assert check_answer(first, run(want).text, "any") == "right", f"{key}: {want} is {run(want).text}"
        assert key[0] != "2" or ("°" in first) != ("°" in plain(asked[0])), f"{key}: the unit stays the same"
        return True
    if place := one_angle(problem, before):
        assert is_near(value(plain(asked[-1]), place), value(first)), f"{key}: it's {value(plain(asked[-1]), place)}"
        return True
    if asked and re.search(r"[xw]", plain(asked[0])) and re.search("Write|Simplify|only", problem) or key.startswith("11."):
        assert all(is_near(value(plain(asked[0]), p), value(first, p)) for p in PLACES), f"{key}: it isn't {first}"
        assert len(re.findall("sin|cos|tan|cot", first)) <= 1
        return True
    if problem.startswith("What is"):
        assert check_answer(first, run(plain(asked[0])).text, "simplest") == "right", f"{key}: it's {run(plain(asked[0])).text}"
        return True
    return False


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    _, text = parse_front_matter(path.read_text(encoding="utf-8"))
    (problems, answers), = ANSWERS.findall(text)
    problems, answers = ITEM.findall(problems), ITEM.findall(answers)
    assert [n for n, _ in problems] == [n for n, _ in answers] and len(problems) >= 7
    before = ""
    for (count, problem), (_, answer) in zip(problems, answers):
        key = f"{int(path.name[:2])}.{count}"
        if key not in BY_HAND:
            assert check_practice(key, problem.strip(), answer.strip(), before), f"{key} is not checked: {problem} {answer}"
        before = problem


def test_a_value_that_is_missing_is_missing():
    for line in ("tan(90°)", "tan(3pi/2)", "sec(pi/2)", "csc(180°)", "cot(0)"):
        with pytest.raises(MathError):
            run(line)
    assert run("cot(pi/2)").text == "0"


def test_the_checks_can_fail():
    for key, problem, answer in [("6.1", "$`135^\\circ`$", "$`55^\\circ`$"), ("6.6", "What is $`\\cos 225^\\circ`$?", "$`\\frac{\\sqrt{2}}{2}`$"), ("5.1", "$`250^\\circ`$", "The second."),
                                 ("7.7", "For which $`\\theta`$ from 0 up to $`2\\pi`$ is $`\\cos \\theta = \\frac{1}{2}`$?", "$`\\theta = \\frac{\\pi}{3}`$"),
                                 ("10.2", "$`\\cos \\theta = \\frac{4}{5}`$, fourth quadrant. What is $`\\sin \\theta`$?", "$`\\frac{3}{5}`$"), ("11.2", "$`\\cos(\\pi - x)`$", "$`\\cos x`$"),
                                 ("5.9", "$`\\cos \\theta`$ is negative and $`\\sin \\theta`$ is positive. In which quadrant is $`\\theta`$?", "The third.")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    for key, problem, answer in [("37.4", "What is $`\\sin^{-1}\\left(\\sin\\frac{2\\pi}{3}\\right)`$?", "$`\\frac{2\\pi}{3}`$"), ("38.7", "Write $`\\sin(\\cos^{-1} x)`$ without trigonometry.", "$`1 - x`$"),
                                 ("39.1", "Find all solutions of $`\\sin x = \\frac{1}{2}`$.", "$`x = \\frac{\\pi}{6} + 2\\pi n`$"), ("40.4", "Find all solutions of $`\\cos x = \\frac{1}{2}`$.", "$`x = \\frac{\\pi}{3} + \\pi n`$"),
                                 ("41.3", "Solve $`\\cos 2x = \\frac{1}{2}`$ for $`0 \\le x < 2\\pi`$.", "$`x = \\frac{\\pi}{6}`$ or $`x = \\frac{5\\pi}{6}`$"), ("42.9", "How many solutions does $`\\sin x = 4`$ have?", "$`1`$"),
                                 ("45.1", "Solve $`\\sin x > \\frac{1}{2}`$ for $`0 \\le x < 2\\pi`$.", "$`\\frac{\\pi}{6} \\le x < \\frac{5\\pi}{6}`$"), ("45.6", "Find all solutions of $`\\tan x > 0`$.", "$`2\\pi n < x < \\frac{\\pi}{2} + 2\\pi n`$"),
                                 ("47.1", "In a triangle, $`a = 12`$, $`A = 30^\\circ`$ and $`B = 45^\\circ`$. How long is $`b`$?", "$`16.96`$"), ("48.8", "In a triangle, $`a = 7`$, $`b = 10`$ and $`A = 30^\\circ`$. How large can $`B`$ be?", "$`45.6^\\circ`$"),
                                 ("48.2", "How many triangles have $`a = 7`$, $`b = 10`$ and $`A = 30^\\circ`$?", "$`1`$"), ("50.8", "A triangle has the sides 8, 9 and 11. Is it acute, right or obtuse?", "Obtuse, because"), ("52.2", "How long is $`a`$? Give the exact value.", "$`8.49`$"),
                                 ("24.1", "Is $`\\cos 2x = 2\\cos x`$ an identity?", "Yes."), ("25.1", "Simplify $`1 - \\sin^2 x`$.", "$`1 - \\sin^2 x`$"), ("26.1", "Prove $`\\sin 2x = 2\\sin x`$.", "$`\\sin 2x = \\sin x + \\sin x = 2\\sin x`$"),
                                 ("27.3", "What is $`\\cos 80^\\circ \\cos 20^\\circ + \\sin 80^\\circ \\sin 20^\\circ`$?", "$`\\frac{\\sqrt{3}}{2}`$"), ("31.3", "Write $`\\sin^2 3x`$ without a square.", "$`\\frac{1 - \\cos 3x}{2}`$"), ("33.1", "Write $`\\cos 4x \\cos x`$ as a sum.", "$`\\cos 4x \\cos x`$"),
                                 ("34.5", "Write $`\\sin x - \\cos x`$ as one wave, with a sine.", "$`\\sqrt{2}\\sin\\left(x + \\frac{\\pi}{4}\\right)`$"), ("16.1", "What's the period of $`y = \\sin 5x`$?", "$`\\frac{\\pi}{5}`$"), ("17.3", "By how much is $`y = \\sin(3x - 6)`$ moved to the right?", "$`6`$"), ("20.6", "Which is the first asymptote of $`y = \\tan x`$ to the right of $`x = 2`$?", "$`x = \\frac{\\pi}{2}`$"),
                                 ("18.9", "What's its formula?", "$`y = 2\\cos\\left(\\frac{\\pi}{4}(x + 1)\\right)`$"), ("15.5", "What's the lowest value of $`y = 10 - 4\\sin x`$?", "$`14`$")]:
        with pytest.raises(AssertionError):
            check_practice(key, problem, answer)
    for tex in (r"\sin(\pi - \theta) = -\sin \theta", r"\frac{180^\circ}{\pi} \approx 57.4^\circ", r"1000^\circ - 2 \cdot 360^\circ = 290^\circ", r"\sec^2 \theta = 2^2 + 1 = 6"):
        with pytest.raises(AssertionError):
            check_chain(tex, "00-wrong")
    for block in ("2\\sin x &= 1 \\\\\nx &= \\frac{\\pi}{6} + 2\\pi n", "\\sin 2x &= \\cos x \\\\\n\\sin x &= \\frac{1}{2}", "\\cos 2x &= 1 \\\\\n2x &= 2\\pi n \\\\\nx &= 2\\pi n"):
        with pytest.raises(AssertionError):
            check_solving(block, "wrong")
    for block in ("c^2 &= 5^2 + 8^2 - 2 \\cdot 5 \\cdot 8 \\cdot \\cos 60^\\circ \\\\\nc^2 &= 89 - 80 \\\\\nc &= 7", "\\sin B &= \\frac{8\\sin 35^\\circ}{6} \\\\\nB &\\approx 49.8^\\circ", "c^2 &= a^2 + b^2 - ab\\cos C", "\\frac{a}{\\sin A} = \\frac{b}{\\sin C}"):
        with pytest.raises(AssertionError):
            check_triangle_block(block, "wrong")
