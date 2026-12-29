"""The lessons about solving equations step by step are right: every practice answer, every table and every example is worked out again.

Nothing here uses SparkQuill's math. The methods are written down once more, with Python's own numbers and with fractions where digits matter.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_math_lessons import NUMERICAL
from .test_rounding_lessons import few, rows
from .test_surface_lessons import body, check_answers, check_examples, is_right

LESSONS = [p for p in NUMERICAL if 16 <= int(p.name[:2]) <= 31]


# --- the methods, once more ----------------------------------------------------------------

def slope(f, x: float, h: float = 1e-5) -> float:
    return (f(x - 2 * h) - 8 * f(x - h) + 8 * f(x + h) - f(x + 2 * h)) / (12 * h)


def tangent(f, x: float, times: int = 1, far: float = 1) -> float:
    for _ in range(times):
        x -= far * f(x) / slope(f, x)
    return x


def chord(f, a, b):
    """Where the line through two points of a curve meets the axis."""
    return (a * f(b) - b * f(a)) / (f(b) - f(a))


def halves(f, a: float, b: float, times: int) -> list:
    """The bracket and its middle, for each step."""
    out = []
    for _ in range(times):
        m = (a + b) / 2
        out.append((a, b, m))
        a, b = (a, m) if f(a) * f(m) <= 0 else (m, b)
    return out


def zero(f, a: float, b: float) -> float:
    a, b, m = halves(f, a, b, 100)[-1]
    return m


def cuts(length, room) -> int:
    return next(n for n in itertools.count() if Q(length) / 2 ** n <= Q(room))


def chain(g, x, times: int) -> list:
    out = [x]
    for _ in range(times):
        out.append(g(out[-1]))
    return out


def jump(a, b, c):
    return a - (b - a) ** 2 / (c - 2 * b + a)


def order(a, b, c) -> float:
    return math.log(c / b) / math.log(b / a)


def changes(f, places) -> int:
    signs = [f(x) > 0 for x in places if f(x)]
    return sum(a != b for a, b in itertools.pairwise(signs))


def first_change(f) -> int:
    return next(k for k in range(50) if f(k) * f(k + 1) < 0)


def settles(g, p: float) -> str:
    """Two starts close to the fixed point tell whether the steps come closer."""
    assert abs(g(p) - p) < 1e-12
    return "Yes" if all(abs(chain(g, p + e, 40)[-1] - p) < abs(e) / 100 for e in (1e-3, -1e-3)) else "No"


def out_of(cs: list, r) -> list:
    """The sums of Horner's way: what's left of a polynomial, and the rest."""
    out = [cs[0]]
    for c in cs[1:]:
        out.append(out[-1] * r + c)
    return out


def rounds(m, b, times: int, at_once: bool) -> list:
    n, v, out = len(b), [Q(0)] * len(b), []
    for _ in range(times):
        old = list(v)
        for i in range(n):
            v[i] = (Q(b[i]) - sum(m[i][j] * (old if at_once else v)[j] for j in range(n) if j != i)) / m[i][i]
        out.append(tuple(v))
    return out


def strong(m) -> str:
    return "Yes" if all(abs(r[i]) > sum(map(abs, r)) - abs(r[i]) for i, r in enumerate(m)) else "No"


def solve2(a, b, c, d, p, q) -> tuple:
    """ax + by = p and cx + dy = q."""
    det = a * d - b * c
    return (p * d - b * q) / det, (a * q - c * p) / det


#: Slopes for which going round and round runs away.
WILD = ("1.5", "-2", "-1.01", "1.1", "3", "-1.25")
ARC, CUBE, CIRCLES = math.atan, lambda x: x ** 3 + x - 1, lambda x: x ** 3 - 2 * x + 2
PLANET = lambda e, m: lambda x: x - e * math.sin(x) - m  # noqa: E731
SMALL, ROD = ((5, 1), (1, 4)), ((2, -1, 0), (-1, 2, -1), (0, -1, 2))
PAIR = (lambda x, y: x * x + y - 3, lambda x, y: x - y + 1)
STEP = solve2(2, 1, 1, -1, 1, -1)
#: The answers, as in test_surface_lessons.
TRUE = {
    16: [3 ** 2 - 7, first_change(lambda x: x * x - 7), first_change(lambda x: x ** 3 - 20), 1 - 3 + 1, changes(lambda x: x ** 3 - 3 * x + 1, range(-2, 3)), "No", "No", first_change(lambda x: x + math.exp(x) - 5), 5],
    17: [1.5, "The right one" if 1.5 ** 2 < 3 else "The left one", halves(lambda x: x * x - 3, 1, 2, 2)[1][2], 8 / 2 ** 5, cuts(1, Q("0.01")), cuts(4, Q("0.01")), 0.2 / 2, 0.001 ** 2, cuts(2, Q("0.01")) - cuts(1, Q("0.01"))],
    18: [chord(lambda x: 4 * x - 2, 0, 1), chord(lambda x: 4 * x - 1, 0, 1), chord(lambda x: -1 + 2.5 * (x - 2), 2, 4), chord(lambda x: x * x - 2, 1, 2), chord(lambda x: x * x - 2, 1, 2) ** 2 - 2,
         "The left one" if chord(lambda x: x * x - 2, 1, 2) ** 2 < 2 else "The right one", 1, "Close to $`a`$" if chord({0: 0.001, 1: -1000}.get, 0, 1) < 0.5 else "Close to $`b`$", "Bisection"],
    19: [tangent(lambda x: x * x - 5, 2), round(tangent(lambda x: x * x - 5, 2, 2), 4), tangent(lambda x: x * x - 16, 1), 3 * 2 ** 2, 0.01 ** 2 / 4, tangent(lambda x: 1 / x - 3, 0.3), 1 / 3, tangent(lambda x: x ** 3 - 9, 2),
         next(n for n in range(9) if 8 * 2 ** n >= 53)],
    20: [zero(lambda x: 2 * x - 6, 0, 10), tangent(CIRCLES, 1), tangent(math.log, 1), tangent(math.log, math.e), tangent(lambda x: (x - 3) ** 2, 5), tangent(lambda x: (x - 3) ** 2, 5, far=2), 1.25, cuts(1, Q(1, 1000)),
         "No" if CIRCLES(0) and CIRCLES(1) else "Yes"],
    21: [chord(lambda x: x * x - 5, 2, 3), chord(lambda x: 6 - 2 * x, 1, 2), "No" if not 1 < chord(lambda x: 6 - 2 * x, 1, 2) < 2 else "Yes", chord(lambda x: x ** 3 - 2, 1, 2), "No" if (-1) ** 2 == 1 ** 2 else "Yes", "5",
         round(4 * (1 + math.sqrt(5)) / 2), 3 * 2, 5],
    22: [order(0.1, 0.05, 0.025), order(1e-1, 1e-3, 1e-9), order(0.2, 0.04, 0.0016), 6, -3 * 2, -3 * 2 ** 3, cuts(1, Q(1, 100)), 0.2 * 0.05, "Order 2"],
    23: [chain(lambda x: x / 2 + 3, 0, 2)[1], chain(lambda x: x / 2 + 3, 0, 2)[2], chain(lambda x: x / 2 + 3, 0, 80)[-1], chain(lambda x: math.sqrt(x + 6), 1, 80)[-1], sum(x for x in range(-9, 10) if x * x == x), "No",
         chain(lambda x: (x + 9 / x) / 2, 1, 80)[-1], 1 + 5 / 8, chain(math.sqrt, 100, 80)[-1]],
    24: [settles(lambda x: x / 3 + 2, 3), settles(lambda x: 4 - x, 2), settles(lambda x: max(-9, min(9, x * x - 2)), 2), settles(lambda x: math.sqrt(x + 2), 2), 0.08 / 2 ** 3, 5, 1 / 4, (1 - 1.6) / 2, slope(lambda x: (x + 9 / x) / 2, 3)],
    25: [jump(0, 4, 6), jump(8, 4, 6), jump(1, 1.9, 1.99), jump(100, 60, 44), "Nowhere" if 7 - 2 * 5 + 3 == 0 else "", 0.3 / 0.6, 5 + sum(2 / 3 ** k for k in range(60)), 2, "No"],
    26: [out_of([1, 0, -7, 6], 1)[2], max(x for x in range(-9, 10) if x * x + x - 6 == 0), 14 / 2, 3 / 2, lambda x, y: (x ** 3 - 8) / (x - 2), 3 ** 2 + 1, 6 - 4, round(tangent(lambda x: x * x - 4, 2.1), 4), sum(range(21))],
    27: [max((0.5, -8, 3), key=abs), 3 / -8, float(few[3].sub(2, 10000)), 1, 30 ** 3 / 3, 2 * 2 ** 3, 1 / 0.001, 0, 2],
    28: [rounds(SMALL, (12, 10), 1, True)[0][0], rounds(SMALL, (12, 10), 1, True)[0][1], rounds(SMALL, (12, 10), 2, True)[1][0], rounds(SMALL, (12, 10), 1, False)[0][1], solve2(5, 1, 1, 4, 12, 10), strong(((5, 2, 1), (1, 4, 2), (2, 2, 5))),
         strong(((3, 3), (1, 2))), rounds(ROD, (0, 0, 100), 1, True)[0][2], rounds(ROD, (0, 0, 100), 3, True)[2][2]],
    29: [PAIR[0](1, 1), PAIR[1](1, 1), slope(lambda x: PAIR[0](x, 1), 1), STEP[0], STEP[1], (1 + STEP[0], 1 + STEP[1]), "Yes" if not PAIR[0](1, 2) and not PAIR[1](1, 2) else "No", 3 * 3, 1],
    30: [(2.1 - 2) ** 2, 2.1 - 2, 100 * 3.01 - 300, 0.004 / 2, 0.8 / 0.2 * 0.01, 0.01, 0.002 / 2, 500 / 1000, "No"],
    31: ["Bisection", "Newton", "Secant", "Round by round", round(2 + 0.5 * math.sin(2), 3), slope(PLANET(0.5, 0), 0), max(0.5 * math.cos(k / 100) for k in range(700)), zero(PLANET(0, 2), 0, 5), 0],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    18: [(r"\frac{0.5 \cdot 1 - 1 \cdot (-0.375)}{1 - (-0.375)} = \frac{0.875}{1.375} \approx 0.6364", chord(CUBE, 0.5, 1))],
    25: [(r"1 - \frac{(-0.5)^2}{0.75 - 1 + 1} = 1 - \frac{0.25}{0.75} = \frac{2}{3}", jump(1, 0.5, 0.75))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def lesson(n: int) -> str:
    return body(LESSONS[n - 16])


def table(n: int, head: str) -> list:
    """The rows of the table with this first line, as numbers where they are some."""
    lines = lesson(n).splitlines()
    at = lines.index(head)
    block = "\n".join(itertools.takewhile(lambda line: line.startswith("|"), lines[at + 2:]))
    number = lambda t: float(t.strip("$`")) if re.fullmatch(r"[$`]*-?[\d.]+[$`]*", t) else t  # noqa: E731
    return [[number(c) for c in r] for r in rows(block)]


def shown(said: float, true: float, text: str = "") -> bool:
    """A rounded number, to as many digits as it shows."""
    digits = max(1, len(repr(said).replace(".", "").replace("-", "").lstrip("0").split("e")[0]))
    return math.isclose(said, true, rel_tol=0.51 * 10 ** (1 - digits), abs_tol=1e-12)


def test_the_table_of_signs():
    f = lambda x: x ** 3 - 4 * x + 1  # noqa: E731
    top, values, signs = rows(lesson(16))[0], rows(lesson(16))[1], rows(lesson(16))[2]
    for x, y, sign in zip(top[1:], values[1:], signs[1:], strict=True):
        x, y = int(x.strip("$`")), int(y.strip("$`"))
        assert f(x) == y and sign == ("+" if y > 0 else "−")
    assert changes(f, range(-3, 4)) == 3 and all(abs(x * x - x + 0.24) < 1e-12 for x in (0.4, 0.6))


def test_the_table_of_bisection():
    steps = halves(CUBE, 0, 1, 5)
    for (_, bracket, middle, value, keep), (a, b, m) in zip(table(17, "| Step | Bracket | Middle | Value there | Keep |"), steps, strict=True):
        assert bracket == f"{a:g} to {b:g}" and middle == m and value == round(CUBE(m), 4) and keep == ("right" if CUBE(m) < 0 else "left")


def test_the_program_for_bisection():
    space: dict = {}
    exec(re.search(r"```python\n(def bisect.*?)```", lesson(17), re.S)[1], space)
    assert abs(space["bisect"](CUBE, 0, 1, 1e-9) - zero(CUBE, 0, 1)) < 1e-9


def test_false_position_crawls():
    f, a, b, middles = lambda x: x ** 10 - 1, 0, 1.3, [m for *_, m in halves(lambda x: x ** 10 - 1, 0, 1.3, 5)]
    for (_, said, half), m in zip(table(18, "| Step | False position | Bisection |"), middles, strict=True):
        a = chord(f, a, b)
        assert f(a) < 0 and said == round(a, 3) and abs(half - m) < 0.00051
    a, f = 0, CUBE
    for _ in range(5):
        a = chord(f, a, 1)
    assert round(a, 5) == 0.68169 and round(zero(f, 0, 1), 5) == 0.68233


def exactly(square: int, x, times: int) -> list:
    return chain(lambda v: (v + square / v) / 2, Q(x), times)


def root(n: int) -> Q:
    return exactly(n, math.isqrt(n), 8)[-1]


def test_the_digits_double():
    for (_, x, error), true in zip(table(19, "| Step | $`x`$ | Error |"), exactly(10, 3, 3), strict=True):
        assert abs(x - true) < 1e-14 and shown(error, float(abs(true - root(10))))
    x = chain(lambda v: v * (2 - 7 * v), 0.2, 4)
    assert [round(v, 6) for v in x[1:4]] == [0.12, 0.1392, 0.142764] and round(x[4], 7) == 0.1428571


def test_newton_gets_lost():
    text = lesson(20)
    step = lambda x: x - (1 + x * x) * ARC(x)  # noqa: E731
    assert [round(v, 3) for v in chain(step, 1.3, 4)[1:]] == [-1.162, 0.859, -0.374, 0.034] and "$`-1.162`$, then to 0.859, $`-0.374`$ and 0.034" in text
    assert [round(v, 3) for v in chain(step, 1.5, 4)[1:4]] == [-1.694, 2.321, -5.114] and round(chain(step, 1.5, 4)[4], 1) == 32.3
    border = zero(lambda x: step(x) + x, 1, 2)
    assert round(border, 2) == 1.39 and abs(chain(step, 1.38, 9)[-1]) < 0.01 < abs(chain(step, 1.40, 4)[-1])
    a, b, x, count = -3, 5, 1, 0
    while abs(x) > 1e-12:
        a, b = (a, x) if x > 0 else (x, b)
        x, count = step(x), count + 1
        assert a < x < b
    assert count == 5


def test_the_secants():
    a, b, f = Q(1), Q(2), lambda x: x * x - 2
    for one, two, new, error in table(21, "| $`a`$ | $`b`$ | Next | Error |"):
        c = chord(f, a, b)
        assert shown(one, float(a)) and shown(two, float(b)) and shown(new, float(c)) and shown(error, float(abs(c - root(2))))
        a, b = b, c


def test_the_three_runners():
    a, b, secants = Q(1), Q(2), []
    for _ in range(4):
        a, b = b, chord(lambda x: x * x - 2, a, b)
        secants.append(abs(b - root(2)))
    newton = [abs(v - root(2)) for v in exactly(2, 1, 4)[1:]]
    for (k, half, two, three), s, n in zip(table(22, "| Step | Bisection | Secant | Newton |"), secants, newton, strict=True):
        assert half == 0.5 ** k and shown(two, float(s)) and shown(three, float(n)), k
    for q, steps in table(22, "| What's left | Steps for one more digit |")[:3]:
        assert next(n for n in range(1, 99) if q ** n <= 0.1 + 1e-12) == steps


def test_the_cosine_key():
    presses = chain(math.cos, 1, 40)
    assert all(round(presses[int(k)], 4) == v for k, v in table(23, "| Press | Number |"))
    assert round(chain(math.cos, 1, 200)[-1], 6) == 0.739085
    assert round(chain(lambda x: math.cos(math.radians(x)), 1, 50)[-1], 5) == 0.99985


def test_the_slopes_of_the_three_rules():
    p = zero(CUBE, 0, 1)
    rules = [lambda x: 1 - x ** 3, lambda x: math.copysign(abs(1 - x) ** (1 / 3), 1 - x), lambda x: 1 / (1 + x * x)]
    lines = [r for r in rows(lesson(24)) if r[0].startswith("$`x = ")]
    for g, (_, m, says) in zip(rules, lines, strict=True):
        assert abs(g(p) - p) < 1e-12 and float(m.strip("$`")) == round(slope(g, p), 2) and says.startswith("runs") == (abs(slope(g, p)) > 1)
    half = lambda x: (x + 1 - x ** 3) / 2  # noqa: E731
    assert [round(v, 4) for v in chain(half, 0.7, 4)[1:]] == [0.6785, 0.6831, 0.6822, 0.6824] and round(slope(half, p), 2) == -0.2
    assert 5.5 < math.log(0.1) / math.log(math.sin(0.739)) < 6.5


def test_the_jumps():
    presses = chain(math.cos, 1, 5)
    for k, (said, far) in enumerate(table(25, "| Chain | Jump |")):
        assert said == round(presses[k], 4) and (far == round(jump(*presses[k - 2:k + 1]), 4) if k > 1 else far == "")
    x = chain(lambda v: jump(v, math.cos(v), math.cos(math.cos(v))), 1, 3)
    assert (round(x[1], 4), round(x[2], 6), round(x[3], 10)) == (0.728, 0.739067, 0.7390851332)
    sums = list(itertools.accumulate((-1) ** k * 4 / (2 * k + 1) for k in range(7)))
    once = [jump(*sums[k:k + 3]) for k in range(5)]
    twice = [jump(*once[k:k + 3]) for k in range(3)]
    assert round(sums[-1], 3) == 3.284 and [round(v, 4) for v in once] == [3.1667, 3.1333, 3.1452, 3.1397, 3.1427] and [round(v, 4) for v in twice] == [3.1421, 3.1415, 3.1416]


def test_the_shock():
    """The polynomial with the zeros 1 to 20, and one coefficient changed by 2^-23: exact signs show the zeros that are still real."""
    f = lambda x: math.prod(x - k for k in range(1, 21)) - Q(1, 2 ** 23) * x ** 19  # noqa: E731
    places = [Q(k, 100) for k in range(1, 2400)]
    real = [x for x, y in itertools.pairwise(places) if f(x) * f(y) < 0]
    assert len(real) == 10 and Q("20.84") <= real[-1] <= Q("20.85") and max(real[:-1]) < 10
    g = lambda z: math.prod(z - k for k in range(1, 21)) - z ** 19 / 2 ** 23  # noqa: E731
    z = 16.73 + 2.81j
    for _ in range(20):
        z -= g(z) * 1e-6 / (g(z + 1e-6) - g(z))
    assert (round(z.real, 2), round(z.imag, 2)) == (16.73, 2.81)


def test_three_digits_wipe_out_a_row():
    m = few[3]
    y = m.div(m.sub(2, 10000), m.sub(1, 10000))
    assert y == 1 and m.div(m.sub(1, y), "0.0001") == 0
    y = m.div(m.sub(1, "0.0002"), m.sub(1, "0.0001"))
    assert y == 1 and m.sub(2, y) == 1
    x, y = solve2(Q("0.0001"), 1, 1, 1, 1, 2)
    assert (round(float(x), 4), round(float(y), 4)) == (1.0001, 0.9999)
    two = few[2]
    y = two.div(two.sub(3, 1000), two.sub(1, 1000))
    assert y == 1 and two.div(two.sub(1, y), "0.001") == TRUE[27][7] and two.sub(3, two.div(two.sub(1, "0.003"), two.sub(1, "0.001"))) == TRUE[27][8]
    assert round(float(solve2(Q("0.001"), 1, 1, 1, 1, 3)[0]), 3) == 2.002


def test_the_rounds():
    m, b = ((4, 1), (1, 3)), (9, 5)
    first, second = [[r for r in rows(part) if r[0].isdigit()] for part in lesson(28).split("## Use it at once")]
    for lines, at_once in ((first[1:], True), (second, False)):
        for (_, x, y), v in zip(lines, rounds(m, b, len(lines), at_once), strict=True):
            assert (float(x.strip("$`")), float(y.strip("$`"))) == tuple(round(float(c), 4) for c in v)
    assert [round(float(v)) for v in rounds(ROD, (0, 0, 100), 60, False)[-1]] == [25, 50, 75]


def test_the_circle_and_the_hyperbola():
    x, y = Q(2), Q(1, 2)
    seen = []
    for _ in range(3):
        p, q = solve2(2 * x, 2 * y, y, x, 4 - x * x - y * y, 1 - x * y)
        x, y = x + p, y + q
        seen.append((float(x), float(y)))
    assert [tuple(round(v, 4) for v in p) for p in seen][:1] == [(1.9333, 0.5167)] and tuple(round(v, 6) for v in seen[1]) == (1.931853, 0.517637)
    a = math.sqrt(2 + math.sqrt(3))
    assert abs(seen[2][0] - a) < 1e-10 and abs(seen[2][1] - 1 / a) < 1e-10


def test_the_planet():
    f = PLANET(0.5, 1)
    assert round(f(1), 2) == -0.42 and round(f(2), 2) == 0.55
    assert [round(v, 4) for v in chain(lambda x: 1 + 0.5 * math.sin(x), 1, 4)[1:]] == [1.4207, 1.4944, 1.4985, 1.4987]
    true = zero(f, 1, 2)
    x = chain(lambda v: v - f(v) / (1 - 0.5 * math.cos(v)), 1, 4)
    assert (round(x[1], 4), round(x[2], 4), round(x[3], 6)) == (1.5765, 1.5002, 1.498702) and round(true, 9) == 1.498701134 and abs(x[4] - true) < 1e-10
    assert round(0.5 * math.cos(true), 3) == 0.036


def test_when_to_stop():
    assert 1.1 ** 1 - 1 > 0.0999 and abs((1.1 - 1) ** 3 - 0.001) < 1e-12 and math.ulp(1e6) < 1.2e-10
    e = 0.01
    step, left = 0.1 * e, 0.9 * e
    assert abs(left / step - 9) < 1e-9 and abs(0.9 / 0.1 - 9) < 1e-9


def test_the_checks_can_fail():
    for said, true in [("$`4`$", TRUE[16][4]), ("$`8`$", TRUE[17][5]), ("$`\\frac{5}{4}`$", TRUE[18][3]), ("Yes", TRUE[24][1]), ("$`(1, 1)`$", TRUE[29][5]), ("$`x^2 - 2x + 4`$", TRUE[26][4])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
