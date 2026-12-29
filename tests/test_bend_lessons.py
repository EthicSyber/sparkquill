"""The lessons about curves through points are right: every practice answer, every table and every example is worked out again.

Nothing here uses SparkQuill's math. The curves are built once more, with fractions, and never in the way that the tools do it.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_math_lessons import NUMERICAL
from .test_rounding_lessons import rows
from .test_surface_lessons import body, check_answers, check_examples, is_right

LESSONS = [p for p in NUMERICAL if 32 <= int(p.name[:2]) <= 47]


# --- the curves, once more ----------------------------------------------------------------

def solve(rows_) -> list:
    """A linear system by plain elimination, with fractions."""
    m = [[Q(v) for v in r] for r in rows_]
    n = len(m)
    for i in range(n):
        p = next(r for r in range(i, n) if m[r][i])
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                c = m[r][i] / m[i][i]
                m[r] = [a - c * b for a, b in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]


def poly(cs):
    return lambda x: sum(c * x ** k for k, c in enumerate(cs))


def through(points) -> list:
    """The numbers of the polynomial through the points, from a linear system."""
    return solve([[Q(x) ** k for k in range(len(points))] + [y] for x, y in points])


def at(points, x):
    return poly(through(points))(Q(x))


def block(places, i: int, x):
    """The polynomial that's 1 at one place and 0 at the others."""
    return math.prod((Q(x) - a) / (places[i] - a) for k, a in enumerate(places) if k != i)


def step(points):
    """The divided difference of all points: the highest number of the polynomial."""
    return through(points)[-1]


def far(places, x):
    return abs(math.prod(Q(x) - a for a in places))


def fit(points, degree: int) -> list:
    n = degree + 1
    return solve([[sum(Q(x) ** (i + j) for x, _ in points) for j in range(n)] + [sum(y * Q(x) ** i for x, y in points)] for i in range(n)])


def hidden(points, degree: int):
    return sum((poly(fit(points[:k] + points[k + 1:], degree))(x) - y) ** 2 for k, (x, y) in enumerate(points))


def cubic(a, u, m, b, v, w) -> list:
    """Two values and two slopes, from a linear system."""
    return solve([[1, a, a ** 2, a ** 3, u], [0, 1, 2 * a, 3 * a ** 2, m], [1, b, b ** 2, b ** 3, v], [0, 1, 2 * b, 3 * b ** 2, w]])


def spline(points, ends=None) -> list:
    """All the numbers of all the cubics from one large system of wishes, as the lesson counts them."""
    n = len(points) - 1
    row = lambda k, cs, right: [0] * (4 * k) + cs + [0] * (4 * (n - len(cs) // 4 - k)) + [right]  # noqa: E731
    slope, bend = lambda x: [0, 1, 2 * x, 3 * x * x], lambda x: [0, 0, 2, 6 * x]
    minus = lambda cs: [-c for c in cs]  # noqa: E731
    wishes = [row(k, [x ** j for j in range(4)], y) for k in range(n) for x, y in points[k:k + 2]]
    wishes += [row(k - 1, f(points[k][0]) + minus(f(points[k][0])), 0) for k in range(1, n) for f in (slope, bend)]
    first, last = points[0][0], points[-1][0]
    wishes += [row(0, bend(first), 0), row(n - 1, bend(last), 0)] if ends is None else [row(0, slope(first), ends[0]), row(n - 1, slope(last), ends[1])]
    found = solve(wishes)
    return [found[4 * k:4 * k + 4] for k in range(n)]


def slope_at(cs, x):
    return cs[1] + 2 * cs[2] * x + 3 * cs[3] * x * x


def pulled(points, t) -> tuple:
    """A point of a Bézier curve, from the weights."""
    n = len(points) - 1
    return tuple(sum(math.comb(n, k) * (1 - Q(t)) ** (n - k) * Q(t) ** k * p[i] for k, p in enumerate(points)) for i in range(len(points[0])))


def go(p, q, t) -> tuple:
    return tuple(a + Q(t) * (b - a) for a, b in zip(p, q))


def edges(n: int) -> list:
    return [math.cos((2 * k - 1) * math.pi / (2 * n)) for k in range(1, n + 1)]


def even(n: int, a: float = -1, b: float = 1) -> list:
    return [a + (b - a) * k / (n - 1) for k in range(n)]


def worst(f, curve, a: float, b: float, parts: int = 200) -> float:
    return max(abs(f(x) - curve(x)) for x in (a + (b - a) * k / parts for k in range(parts + 1)))


def one_curve(f, places):
    """The polynomial through the points, from Lagrange's blocks."""
    ys = [f(x) for x in places]
    return lambda x: sum(y * math.prod((x - a) / (p - a) for a in places if a != p) for p, y in zip(places, ys))


def dots(xs, ys, x):
    k = next((i for i in range(1, len(xs) - 1) if x < xs[i]), len(xs) - 1)
    return ys[k - 1] + (ys[k] - ys[k - 1]) * (x - xs[k - 1]) / (xs[k] - xs[k - 1])


def smooth(f, a: float, b: float, n: int):
    """The natural spline through even points, from its second derivatives."""
    h, xs = (b - a) / (n - 1), even(n, a, b)
    ys = [f(x) for x in xs]
    bends = [0.0] * n
    for _ in range(200):
        for k in range(1, n - 1):
            bends[k] = (6 * (ys[k - 1] - 2 * ys[k] + ys[k + 1]) / h ** 2 - bends[k - 1] - bends[k + 1]) / 4

    def curve(x):
        k = min(max(math.ceil((x - a) / h), 1), n - 1)
        s, t = (xs[k] - x) / h, (x - xs[k - 1]) / h
        return s * ys[k - 1] + t * ys[k] + h * h / 6 * ((s ** 3 - s) * bends[k - 1] + (t ** 3 - t) * bends[k])
    return curve


def four(f, a: float, b: float, n: int) -> list:
    """The largest errors of the four curves of the last lesson."""
    xs = even(n, a, b)
    ys = [f(x) for x in xs]
    crowd = [(a + b) / 2 + (b - a) / 2 * c for c in edges(n)]
    return [worst(f, c, a, b) for c in (one_curve(f, xs), one_curve(f, crowd), lambda x: dots(xs, ys, x), smooth(f, a, b, n))]


HILL = lambda x: 1 / (1 + 25 * x * x)  # noqa: E731
THREE, PLACES, STEPS, BACK = [(0, 1), (1, 3), (2, 2)], (0, 1, 3), [(1, 2), (2, 5), (4, 1)], [(0, 2), (2, 6), (4, 0)]
ROAD, FOUR, TOP = [(0, 1), (2, 5), (3, 2), (6, 8)], [(0, 0), (1, 2), (2, 1), (3, 3)], [(0, 0), (1, 1), (2, 0)]
COFFEE = [(0, 80), (5, 68), (10, 59), (15, 52)]
PLANT = [(0, 1), (1, Q("2.8")), (2, Q("5.1")), (3, Q("7.2")), (4, Q("8.9"))]
HAND, BOW, SOFT = [(0, 0), (1, 3), (2, 4)], [(0, 0), (4, 8), (8, 0)], lambda t: 3 * t ** 2 - 2 * t ** 3
PIECE, PART = cubic(0, 0, 1, 1, 2, 0), spline(FOUR)
#: The answers, as in test_surface_lessons.
TRUE = {
    32: [at([(2, 5), (6, 13)], 3), at([(2, 5), (6, 13)], 5), at([(10, 50), (20, 80)], 14), Q(14 - 10, 20 - 10), at([(1, 8), (5, 2)], 2), at([(90, 1), (60, 4)], 70), at([(0, 4), (1, 10)], Q(1, 2)), at([(1, 1), (3, 9)], 2) - 4, at([(0, 3), (4, 3)], Q("1.7"))],
    33: [(0 - 1) * (0 - 3), 1 * (1 - 3), 3 * (3 - 1), block(PLACES, 0, 2), at([(0, 3), (1, 2), (3, 6)], 2), block(PLACES, 1, 3), sum(block(PLACES, k, 2) for k in range(3)), 5, lambda x, y: x],
    34: [step(STEPS[:2]), step(STEPS[1:]), step(STEPS), at(STEPS, 3), 4, 4 + 2 * 2 + 3 * 2 * 1, step([(2, 4), (5, 25)]), step([(1, 1), (2, 4), (5, 25)]), 0],
    35: [at(BACK[:2], 1), at(BACK[1:], 1), Q(1, 4), at(BACK, 1), at(BACK, 1) - at(BACK[:2], 1), 3 + 2 + 1, 6, at([(-2, 1), (4, 3)], 0), "No"],
    36: [far((0, 1, 2), Q(1, 2)), far((0, 1, 2), Q(1, 2)) / 6, 8 * far((0, 1, 2), Q(1, 2)) / 6, far((0, 1, 2), 1), 0, 5, Q("0.2") ** 2 / 8, 3 ** 2, math.sqrt(8 * 0.02)],
    37: [HILL(0), HILL(1), HILL(0.2), 10, "No" if worst(HILL, one_curve(HILL, even(19)), -1, 1) > worst(HILL, one_curve(HILL, even(11)), -1, 1) else "Yes", "Near the edges", far(range(5), Q(1, 2)), far(range(5), Q(3, 2)), 0.01 * 6],
    38: [0, max(edges(2)), max(edges(3)), 5 + 5 * edges(3)[1], max(abs(math.prod(x / 1000 - c for c in edges(4))) for x in range(-1000, 1001)), max(abs(math.prod(x / 1000 - c for c in edges(6))) for x in range(-1000, 1001)), far((-1, 0, 1), Q(1, 2)),
         "No" if max(edges(5)) < 1 else "Yes", "No"],
    39: [at([(0, 10), (1, 12)], 20), at([(5, 110), (6, 117)], 25), far((0, 1, 2), Q(3, 2)), far((0, 1, 2), 6), far((0, 1, 2), 6) / far((0, 1, 2), Q(3, 2)), "Inside", at(COFFEE[2:], 20), at(COFFEE[2:], 60), 1 + 10 * 9 * 8],
    40: [3, at(ROAD[:2], 1), at(ROAD[1:3], Q("2.5")), at(ROAD[2:], 5), step(ROAD[2:]), 0.04 / 4, math.isqrt(100), next(k for k in range(99) if 2 ** k >= 500), worst(lambda x: x * x, lambda x: dots([0, 1], [0, 1], x), 0, 1)],
    41: [4, poly(PIECE)(Q(1, 2)), slope_at(PIECE, Q(1, 2)), SOFT(Q(1, 2)), SOFT(Q(1, 4)), slope_at([0, 0, 3, -2], Q(1, 2)), Q(7 - 1, 3 - 0), cubic(0, 0, 1, 1, 0, 1)[3], "The line $`y = 2x + 1`$" if cubic(1, 3, 2, 4, 9, 2) == [1, 2, 0, 0] else ""],
    42: [4, 16, poly(PART[0])(Q(1, 2)), poly(PART[1])(Q(3, 2)), slope_at(PART[0], 0), 2 * PART[0][2], slope_at([0, 1, 0, 1], 1), 6 * 1, "No"],
    43: [step(TOP[1:]), 3 * (step(TOP[:2]) + step(TOP[1:])), slope_at(spline(TOP)[0], 1), slope_at(spline(TOP)[0], 0), slope_at(spline(TOP)[1], 2), slope_at(spline(FOUR[:3], (0, 0))[0], 1), 100, 3, "20 milliseconds"],
    44: [pulled([(2, 1), (4, 5), (6, 1)], 0), pulled([(2, 1), (4, 5), (6, 1)], Q(1, 2)), "No" if all(pulled([(2, 1), (4, 5), (6, 1)], Q(k, 100)) != (4, 5) for k in range(101)) else "Yes", pulled([(0,), (1,), (0,), (0,)], Q(1, 2))[0],
         pulled([(1,)] * 4, Q(1, 3))[0], pulled([(1,), (0,), (0,)], Q(1, 4))[0], pulled([(0, 0), (0, 4), (4, 4), (4, 0)], Q(1, 2))[1], Q(7 - 1, 3 - 1), "No"],
    45: [go(*BOW[:2], Q(1, 2)), go(*BOW[1:], Q(1, 2)), pulled(BOW, Q(1, 2)), go(*BOW[:2], Q(1, 2)), 3, 3 + 2 + 1, 2 ** 5, go((1, 5), (2, 2), 2), "A straight line"],
    46: [at([HAND[0], HAND[2]], 1), (3 - at([HAND[0], HAND[2]], 1)) ** 2, at(HAND[:2], 2), at(HAND[1:], 0), hidden(HAND, 1), Q(7, 2) ** 2, hidden(HAND, 0), min(range(2), key=lambda k: hidden(HAND, k)), 7],
    47: ["A spline", "Chebyshev", "Bézier", "A best fit", "Hermite", "A broken line", 9 * 4, 0.1 / 2, "Runge"],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    32: [(r"4.4721 + 0.4 \cdot 0.1105 = 4.5163", 4.5163)],
    34: [(r"\frac{3 - (-\frac{3}{2})}{3 - 0} = \frac{3}{2}", step([*THREE, (3, 7)]))],
    35: [(r"\frac{1}{4} \cdot 4 + \frac{3}{4} \cdot 2.5 = 2.875", at(THREE, Q(3, 2)))],
    44: [(r"\left(\frac{5}{4}, 1\right)", pulled([(0, 0), (1, 2), (3, 0)], Q(1, 2)))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def lesson(n: int) -> str:
    return body(LESSONS[n - 32])


def table(n: int, head: str) -> list:
    """The rows of the table with this first line, as numbers where they are some."""
    lines = lesson(n).splitlines()
    start = lines.index(head)
    block_ = "\n".join(itertools.takewhile(lambda line: line.startswith("|"), lines[start + 2:]))
    number = lambda t: float(t.strip("$`")) if re.fullmatch(r"[$`]*-?[\d.]+[$`]*", t) else t  # noqa: E731
    return [[number(c) for c in r] for r in rows(block_)]


def shown(said: float, true: float) -> bool:
    """A rounded number, to as many digits as it shows."""
    digits = max(1, len(repr(said).replace(".", "").replace("-", "").lstrip("0")))
    return math.isclose(said, true, rel_tol=0.51 * 10 ** (1 - digits), abs_tol=1e-12)


def test_the_table_of_roots():
    said = 4.4721 + 0.4 * round(4.5826 - 4.4721, 4)
    assert (round(math.sqrt(20), 4), round(math.sqrt(21), 4), round(said, 4), round(math.sqrt(20.4), 4)) == (4.4721, 4.5826, 4.5163, 4.5166)


def test_the_same_curve_in_both_forms():
    assert through(THREE) == [1, Q(7, 2), Q(-3, 2)]
    newton = lambda x: 1 + 2 * x - Q(3, 2) * x * (x - 1) + Q(3, 2) * x * (x - 1) * (x - 2)  # noqa: E731
    nested = lambda x: 1 + x * (2 + (x - 1) * (Q(-3, 2) + (x - 2) * Q(3, 2)))  # noqa: E731
    assert all(newton(Q(x)) == nested(Q(x)) == at([*THREE, (3, 7)], x) for x in range(-3, 9))
    squares = [(x, x * x) for x in (1, 2, 4, 7)]
    assert [step(squares[k:k + 2]) for k in range(3)] == [3, 6, 11] and [step(squares[k:k + 3]) for k in range(2)] == [1, 1] and step(squares) == 0


def test_reading_backwards():
    f = lambda x: x ** 3 + x - 1  # noqa: E731
    points = [(f(Q(x, 10)), Q(x, 10)) for x in (6, 7, 8)]
    assert [float(y) for y, _ in points] == [-0.184, 0.043, 0.312]
    text = lesson(35)
    for v in (at(points[:2], 0), at(points[1:], 0), at(points, 0)):
        assert f"{float(v):.5f}" in text


def test_the_errors_of_the_sine():
    points = [(x, math.sin(x)) for x in range(4)]
    curve = one_curve(math.sin, range(4))
    assert (round(curve(1.5), 5), round(math.sin(1.5), 5), round(math.sin(1.5) - curve(1.5), 4)) == (0.97599, 0.99749, 0.0215) and len(points) == 4
    assert round(curve(6), 1) == -7.8 and round(math.sin(6), 2) == -0.28 and far(range(4), 6) / far(range(4), Q(3, 2)) == 640


def test_the_errors_of_the_hill():
    for n, said in table(37, "| Points | Largest error |"):
        assert shown(said, worst(HILL, one_curve(HILL, even(int(n))), -1, 1)), n
    for n, one, two in table(38, "| Points | Even places | Chebyshev's places |")[:3]:
        n = int(n)
        assert shown(two, 1 / 2 ** (n - 1)) and shown(one, max(abs(math.prod(x / 1000 - c for c in even(n))) for x in range(-1000, 1001)))
    text = lesson(38).split("## Runge's hill again")[1]
    for n, one, two in rows(text)[1:4]:
        assert shown(float(one.strip("$`")), worst(HILL, one_curve(HILL, even(int(n))), -1, 1)) and shown(float(two.strip("$`")), worst(HILL, one_curve(HILL, edges(int(n))), -1, 1))
    for (_, said), true in zip(table(42, "| Curve | Largest error |"), four(HILL, -1, 1, 11), strict=True):
        assert shown(said, true)
    middle = max(abs(math.prod((x / 1000 - a) / (0 - a) for a in even(11) if abs(a) > 1e-9)) for x in range(-1000, 1001))
    assert 6 < middle < 6.5


def test_the_coffee():
    assert at(COFFEE, 20) == 46 and at(COFFEE, 60) == -86
    left = [y - 20 for _, y in COFFEE]
    assert left == [60, 48, 39, 32] and all(0.8 <= b / a < 0.83 for a, b in itertools.pairwise(left)) and round(20 + 60 * 0.815 ** 12) == 25
    drawn = lambda t: 80 - 12 * t + 3 * t * (t - 1) / 2 - t * (t - 1) * (t - 2) / 6  # noqa: E731
    assert all(abs(drawn(x / 5) - float(at(COFFEE, x))) < 1e-9 for x in range(0, 60, 7))


def test_the_broken_line():
    for h, said, limit in table(40, "| Step | Largest error | Limit |"):
        xs = [k * h for k in range(round(3 / h) + 1)]
        ys = [math.sin(x) for x in xs]
        assert shown(said, worst(math.sin, lambda x: dots(xs, ys, x), 0, 3, 3000)) and shown(limit, h * h / 8)
    space: dict = {}
    exec(re.search(r"```python\n(.*?)```", lesson(40), re.S)[1], space)
    xs, ys = zip(*ROAD)
    assert [space["dots"](xs, ys, x) for x in (0, 1, 2.5, 5, 6)] == [1, 3, 3.5, 6, 8]


def test_the_pieces_of_the_splines():
    assert PIECE == [0, 1, 4, -3] and PART == [[0, 3, 0, -1], [-3, 12, -9, 2], [21, -24, 9, -1]]
    assert [slope_at(PART[min(k, 2)], x) for k, x in enumerate(range(4))] == [3, 0, 0, 3]
    natural, held = spline(FOUR[:3]), spline(FOUR[:3], (0, 0))
    second = lambda t: 2 + Q(1, 2) * (t - 1) - Q(9, 4) * (t - 1) ** 2 + Q(3, 4) * (t - 1) ** 3  # noqa: E731
    assert natural[0] == [0, Q(11, 4), 0, Q(-3, 4)] and all(poly(natural[1])(x) == second(x) for x in range(5)) and held == [[0, 0, Q(21, 4), Q(-13, 4)], [-6, 18, Q(-51, 4), Q(11, 4)]]
    bend = lambda pieces: sum(4 * c[2] ** 2 + 12 * c[2] * c[3] * (2 * k + 1) + 12 * c[3] ** 2 * (3 * k * k + 3 * k + 1) for k, c in enumerate(pieces))  # noqa: E731
    assert bend(natural) < bend(held)


def test_a_smooth_piece_is_a_pulled_curve():
    """Pulling points at a third of the way give the piece with the slopes of the lesson."""
    h, points = Q(1, 3), [(0, 0), (Q(1, 3), Q(1, 3) * 1), (Q(2, 3), 2 - 0), (1, 2)]
    for t in (h, Q(1, 2), Q(4, 5)):
        assert pulled(points, t) == (t, poly(PIECE)(t))
    first, second = [(0, 0), (1, 2), (2, 3)], [(2, 3), (5, 6), (8, 0)]
    for t in (h, Q(1, 2)):
        assert pulled(first, t) == pulled(BOW, t / 4) and pulled(second, t) == pulled(BOW, Q(1, 4) + t * Q(3, 4))


def test_the_plant():
    for degree, known, unseen in table(46, "| Degree | Squares, all points known | Squares, point hidden |"):
        cs = fit(PLANT, int(degree))
        assert shown(known, float(sum((poly(cs)(x) - y) ** 2 for x, y in PLANT))) and shown(unseen, float(hidden(PLANT, int(degree))))
    assert fit(PLANT, 1) == [Q("0.96"), Q("2.02")] and at(PLANT, 5) == Q("10.5") and poly(fit(PLANT, 1))(5) == Q("11.06")
    assert through(PLANT) == [1, Q(143, 120), Q(199, 240), Q(-29, 120), Q(1, 48)]


def test_the_last_table():
    lines = table(47, r"| Curve | $`\sin x`$ from 0 to π | $`e^x`$ from 0 to 2 | $`\sqrt{x^2}`$ from −1 to 1 |")
    for k, true in enumerate((four(math.sin, 0, math.pi, 6), four(math.exp, 0, 2, 6), four(abs, -1, 1, 6))):
        assert all(shown(r[k + 1], v) for r, v in zip(lines, true, strict=True)), k


def test_the_checks_can_fail():
    for said, true in [("$`6`$", TRUE[32][0]), ("$`\\frac{1}{3}`$", TRUE[33][3]), ("$`\\frac{13}{3}`$", TRUE[34][3]), ("Yes", TRUE[42][8]), ("$`(3, 4)`$", TRUE[44][1]), ("$`x + 1`$", TRUE[33][8])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
