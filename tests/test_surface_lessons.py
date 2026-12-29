"""The lessons about functions of several variables are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. ``texmath`` works out the TeX, a slope is measured with two values close to each other, and a tangent
is tested against the slopes of its surface.
"""
import itertools
import math
import re
from functools import partial

import pytest

from sparkquill.academy import parse_front_matter

from .test_math_lessons import ANSWERS, BLOCK, INLINE, ITEM, MULTIVARIABLE
from .test_matrix_lessons import split
from .texmath import is_near, letters, value

LESSONS = [p for p in MULTIVARIABLE if int(p.name[:2]) <= 15]
SPOTS = ((0.7, 1.3, 0.9), (1.4, 0.8, 1.7), (1.1, 0.3, 0.6))
STEP = 1e-3


def slope(f, i: int, *at) -> float:
    """The slope of f if only letter number i moves."""
    move = lambda k: f(*(v + k * STEP * (j == i) for j, v in enumerate(at)))  # noqa: E731
    return (8 * (move(1) - move(-1)) - (move(2) - move(-2))) / (12 * STEP)


def d(f, *order: int):
    """The derivative for one letter after the other, as a function."""
    for i in order:
        f = partial(slope, f, i)
    return f


def grad(f, *at) -> tuple:
    return tuple(slope(f, i, *at) for i in range(len(at)))


def toward(f, at: tuple, way: tuple) -> float:
    return sum(a * b for a, b in zip(grad(f, *at), way)) / math.hypot(*way)


def plane(f, *at):
    """The plane that touches the surface z = f above a point."""
    return lambda x, y: f(*at) + slope(f, 0, *at) * (x - at[0]) + slope(f, 1, *at) * (y - at[1])


def bowl(x, y):
    return x * x + y * y


def ball(x, y, z):
    return x * x + y * y + z * z


def saddle(x, y):
    return x * x - y * y


def product(*v):
    return math.prod(v)


def hill(x, y):
    return 9 - x * x - 2 * y * y


def ring(x, y):
    return x * y / (x * x + y * y)


def tied(f, x: int, z: int, *at) -> float:
    return -slope(f, x, *at) / slope(f, z, *at)


e, far = math.exp, math.hypot
SOLID = lambda x, y: x ** 3 * y * y  # noqa: E731
FIVE = lambda x, y: x * x * y ** 3 + 4 * x  # noqa: E731
#: The answers. A number or a tuple is a value, a function is a formula in x, y, z (or in the letters after it), and a text is the start of
#: the answer. ("touch", f, point) is a line or a plane that touches a level curve or surface.
TRUE = {
    0: [4 * 5 - 15, 25 * 2 - 6, 3 + 2 * 9 + 14 / 2, (lambda a: a * (a + 1), "a"), 6 + 6 + 4, r"$`x + y \ge 0`$", max(25 - bowl(x, y) for x in range(-3, 4) for y in range(-3, 4)), 4, 2],
    1: [bowl(3, 4), saddle(2, 3), (0, 0, 7), (0, 0, 6), (3, 0, 0), (1, -4), far(6, 8), "A trough", "Yes"],
    2: [lambda x, y: bowl(2, y), lambda x, y: x * 3, lambda x, y: 5 - x * x - 4, lambda x, y: 0, lambda x, y: x * x - x * (2 * x), math.sqrt(100 - 36), 9, 1, 28],
    3: ["$`x^2 + y^2 = 25`$", "$`xy = 12`$", 18, (0, 4), "$`y = x^2`$", 100 * 20 / 50, 0, 3, "Steeper"],
    4: [9 + 10, 1, -1, "No", ring(1, 3), 0, (2.0001 ** 2 - 1.9999 ** 2) / (2.0001 - 1.9999), math.sin(1e-6) / 1e-6, "No"],
    5: [d(SOLID, 0), d(SOLID, 1), d(lambda x, y: 5 * x - 3 * y + x * y, 0), d(lambda x, y: x * e(y), 1), d(lambda x, y: math.sin(4 * x - y), 0), d(lambda x, y: math.log(bowl(x, y)), 1), d(lambda x, y: x * x + x * y, 0)(1, 2), 7, d(lambda x, y, z: x * y * y * z ** 3, 2)],
    6: [d(SOLID, 0, 1)(1, 5), d(FIVE, 0, 0), d(FIVE, 1, 1), d(FIVE, 0, 1), d(lambda x, y: x * e(y), 1, 0), 0, 0, d(lambda x, y: x * x * y ** 3, 0, 1, 1), "Yes"],
    7: [plane(bowl, 1, 1), plane(product, 2, 3), plane(saddle, 2, 1), plane(lambda x, y: x * x * y, 1, 2), plane(lambda x, y: e(x + y), 0, 0), plane(lambda x, y: 5 + 2 * x - y, 3, 3), plane(bowl, 1, 1)(2, 1), (*grad(product, 2, 3), -1), lambda x, y: 12],
    8: [plane(product, 3, 4)(3.1, 4.2), 3.1 * 4.2 - 13, plane(bowl, 1, 2)(1.1, 2.1), plane(far, 3, 4)(3.05, 3.95), 8, (slope(lambda r, h: math.pi * r * r * h, 0, 5, 10) * 0.1), 3, 5, plane(lambda x, y: x * x * y, 2, 3)(2.1, 3.2) - 12],
    9: [3, "No", 1, far(1, 1) / far(1, 1), (2, 5), "Yes", "No", 0, ring(1e-5, -1e-5)],
    10: [grad(bowl, 1, 2), grad(product, 3, 5), grad(lambda x, y: x * x * y, 1, -1), 5, far(*grad(lambda x, y: 2 * x * x + y * y, 1, 2)), tuple(-v for v in grad(bowl, 1, 2)), (2, 0), grad(lambda x, y: 100 - x * x - 2 * y * y, 3, 2), grad(product, 1, 2, 3)],
    11: [toward(bowl, (1, 2), (1, 0)), toward(bowl, (1, 2), (3, 4)), toward(bowl, (1, 2), (-3, -4)), toward(product, (2, 3), (1, 1)), toward(product, (2, 3), (2, -3)), far(5, 12), 5, toward(lambda x, y: 3 * x + 4 * y, (1, 1), (-4, 3)), toward(product, (1, 1, 1), (1, 2, 2))],
    12: [grad(bowl, 3, 4), ("touch", bowl, (3, 4)), ("touch", product, (2, 3)), ("touch", saddle, (2, 1)), 90, (-1, 2), ("touch", ball, (1, 2, 3)), ("touch", product, (1, 2, 3)), ("touch", lambda x, y, z: x * x + y * y - z * z, (3, 4, 5))],
    13: [(d(lambda t: t ** 2 * t ** 3, 0), "t"), 0, (d(lambda t: 9 * t * t + math.log(t), 0), "t"), 2 * 3 - 4, 4 * 2 - 6, (d(lambda s, t: bowl(s + t, s - t), 0), "st"), (d(lambda s, t: bowl(s + t, s - t), 1), "st"), 3, 0.5 * 400 - 0.2 * 300],
    14: [lambda x, y, z: tied(ball, 1, 2, x, y, z), tied(ball, 1, 2, 1, 2, 2), tied(lambda x, y: x * x + x * y + y * y, 0, 1, 1, 2), tied(product, 0, 2, 1, 2, 3), tied(lambda x, z: z ** 3 + x * z, 0, 1, 1, 1), -2 / 4, 0, 8 / 2, -1],
    15: [hill(2, 1), grad(hill, 2, 1), far(*grad(hill, 2, 1)), slope(hill, 0, 2, 1), plane(hill, 2, 1), "$`x^2 + 2y^2 = 6`$", sum(-v for v in grad(hill, 2, 1)), max(hill(x, y) for x in range(-3, 4) for y in range(-3, 4)), (2, 1), (1, 0.5)],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    0: [("P(6, 10) = 3 + 12 + 5 = 20", 3 + 2 * 6 + 10 / 2), ("P(6, 30) = 30", 3 + 2 * 6 + 30 / 2)],
    2: [("z = 4 - y^2", lambda x, y: saddle(2, y)), ("z = x^2 - 1", lambda x, y: saddle(x, 1))],
    5: [(r"\frac{\partial f}{\partial x} = 2x \cdot y^3", d(lambda x, y: x * x * y ** 3, 0)), ("f_z = 2xyz", d(lambda x, y, z: x * y * z * z, 2))],
    6: [("f_{xx} = 6xy^2", d(SOLID, 0, 0)), ("f_{xy} = 6x^2 y", d(SOLID, 0, 1)), ("f_{yx} = 6x^2 y", d(SOLID, 1, 0)), ("f_{yy} = 2x^3", d(SOLID, 1, 1)), ("f_{yx} = 2x", d(lambda x, y: x * x * y + math.sin(e(x)), 1, 0))],
    10: [(r"\nabla f = (2x, 4y)", lambda x, y: grad(lambda x, y: x * x + 2 * y * y, x, y)), (r"\sqrt{5} \approx 2.24", far(2, 1))],
    11: [(r"4 \cdot 0.6 + 1 \cdot 0.8 = 3.2", toward(lambda x, y: x * x + x * y, (1, 2), (3, 4))), ("(2x + y, x)", lambda x, y: grad(lambda x, y: x * x + x * y, x, y))],
    12: [("4x + 8y = 16", ("touch", lambda x, y: x * x + 4 * y * y, (2, 1))), ("x + 2y = 4", ("touch", lambda x, y: x * x + 4 * y * y, (2, 1))), ("x + 2y + 2z = 1 + 4 + 4 = 9", ("touch", ball, (1, 2, 2)))],
    13: [(r"4t^6 + 3t^6 = 7t^6", (d(lambda t: (t * t) ** 2 * t ** 3, 0), "t")), (r"3 \cdot 4 - 2 \cdot 5 = 2", 2)],
    14: [(r"-\frac{2x}{2z} = -\frac{x}{z}", lambda x, y, z: tied(ball, 0, 2, x, y, z)), (r"-\frac{1}{2}", tied(ball, 0, 2, 1, 2, 2))],
    15: [("h(2, 1) = 12 - 4 - 2 = 6", hill(2, 1) + 3), (r"|\nabla h| = \sqrt{32} \approx 5.66", far(*grad(hill, 2, 1))), (r"\frac{12}{\sqrt{5}} \approx 5.37", toward(hill, (2, 1), (-2, -1))), ("= 18 - 4x - 4y", lambda x, y: 3 + plane(hill, 2, 1)(x, y)),
         (r"-4 \cdot (-1) + (-4) \cdot 0.5 = 2", 2)],
}


def body(path) -> str:
    return re.sub(r"```graph.*?```", "", parse_front_matter(path.read_text(encoding="utf-8"))[1], flags=re.S)


def is_right(said: str, true) -> bool:
    """Whether the start of an answer is what it has to be."""
    if isinstance(true, str):
        return said.startswith(true)
    tex = INLINE.search(said)[1]
    if isinstance(true, tuple) and true[0] == "touch":
        _, f, at = true
        left, right = tex.split("=")[0], tex.split("=")[-1]
        gap = lambda *p: value(left, dict(zip("xyz", p))) - value(right, {})  # noqa: E731
        g, n = grad(f, *at), grad(gap, *at)
        return abs(gap(*at)) < 1e-9 and max(map(abs, n)) > 0 and all(is_near(g[i] * n[j], g[j] * n[i], 1e-6) for i, j in itertools.combinations(range(len(at)), 2))
    true, names = true if isinstance(true, tuple) and callable(true[0]) else (true, "xyz")
    parts = [p for p in re.split(r"=|\\approx", tex) if p.strip()]
    if not callable(true):
        tuples = isinstance(true, tuple)
        room = 5e-3 if "approx" in tex else 1e-6
        near = lambda v: len(v) == len(true) and all(abs(a - b) < room for a, b in zip(v, true)) if tuples else abs(v - true) < room  # noqa: E731
        return all(near(value(p)) for p in parts if not letters(p))
    if parts[0].strip() == "z" or len(parts) > 1 and re.search(r"_|\\nabla|partial", parts[0]):
        parts = parts[1:]
    count = len(names) if names != "xyz" else 3 if "z" in "".join(parts) else 2
    for spot in SPOTS:
        try:
            v = true(*spot[:count])
        except TypeError:
            v = true(*spot)
        got = [value(p, dict(zip(names, spot))) for p in parts]
        if not all(all(is_near(a, b, 1e-6) for a, b in zip(g, v, strict=True)) if isinstance(v, tuple) else is_near(g, v, 1e-6) for g in got):
            return False
    return True


def check_answers(path, true: list) -> None:
    problems, answers = (dict(ITEM.findall(part)) for part in ANSWERS.search(body(path)).groups())
    assert list(problems) == list(answers) == [str(i + 1) for i in range(len(true))] and len(true) >= 9
    for number, answer in answers.items():
        assert is_right(answer, true[int(number) - 1]), f"{path.stem} {number}: {answer}, and not {true[int(number) - 1]}"


def check_examples(path, said: tuple) -> None:
    """What's said about a function is measured again, and a line of numbers has the same value everywhere."""
    text = body(path)
    for tex, true in said:
        assert tex in text, tex
        assert is_right(f"$`{tex}`$", true), tex
    for found in re.finditer(rf"{BLOCK.pattern}|{INLINE.pattern}", text, flags=re.S | re.M):
        for tex in split(found[1]) if found[1] else [found[2]]:
            tex = re.sub(r"([_^]\{)[a-z]=", r"\1", tex.replace(r"\div", r"\cdot 1 /"))
            if re.search(r"\\(dots|ne|neq|le|ge|to|lim|text|begin|ldots|pm|quad|nabla|partial|infty|varphi|lambda|mu|rho|sum|mp|kappa|oint|iint|iiint|vmatrix|varepsilon)(?![a-z])|2\^\{1024\}|10\^\{400\}|[<>°]|\.\.\.|\\;|\||[+]\d$", tex):
                continue
            plain = [value(p) for p in re.split(r"=|\\approx", tex) if p.strip() and not re.search(r"\\int|\\left ?\[|\\right ?\]|\\bar|\\varphi", p) and not letters(p)]
            room = 0.501 * 10 ** -len(re.search(r"(?:\.(\d+))?\s*$", tex)[1] or "") if "approx" in tex else 1e-9
            assert all(abs(a - b) < room if not isinstance(a, tuple) else a == b for a, b in itertools.pairwise(plain)), f"{path.stem}: {tex}"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def test_the_checks_can_fail():
    for said, true in [("$`(4, 2)`$", TRUE[10][0]), ("$`3x^2 y`$", TRUE[5][0]), ("$`z = 2x + 2y - 3`$", TRUE[7][0]), ("$`3x + 4y = 24`$", TRUE[12][1]), ("$`4x + 3y = 25`$", TRUE[12][1]), ("$`5t^3`$", TRUE[13][0]), ("$`4.5`$", TRUE[11][1])]:
        assert not is_right(said, true), said
