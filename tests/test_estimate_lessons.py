"""The lessons about slopes and areas from numbers are right: every practice answer, every table and every example is worked out again.

Nothing here uses SparkQuill's math. The rules are written down once more, with fractions where that's possible.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_bend_lessons import at, body, solve, through
from .test_math_lessons import NUMERICAL
from .test_surface_lessons import check_answers, check_examples, is_right

LESSONS = [p for p in NUMERICAL if 48 <= int(p.name[:2]) <= 63]


# --- the rules, once more -----------------------------------------------------------------

def ahead(f, x, h):
    return (f(x + h) - f(x)) / h


def both(f, x, h):
    return (f(x + h) - f(x - h)) / (2 * h)


def bend(a, b, c, h=1):
    return ((c - b) / Q(h) - (b - a) / Q(h)) / Q(h) if not isinstance(h, float) else (a - 2 * b + c) / h ** 2


def counts(places, order: int) -> list:
    """The numbers of a stencil, from the derivative of each Lagrange polynomial."""
    out = []
    for k, p in enumerate(places):
        cs = through([(q, int(i == k)) for i, q in enumerate(places)])
        out.append(math.factorial(order) * cs[order])
        assert p == places[k]
    return out


def use(places, order, f, x, h):
    return sum(float(w) * f(x + p * h) for p, w in zip(places, counts(places, order))) / h ** order


def slope_in(points, x):
    """The slope of the curve through all these points."""
    return sum(k * c * Q(x) ** (k - 1) for k, c in enumerate(through(points)) if k)


def slants(points):
    return sum(Q(b - a) * Q(u + v) / 2 for (a, u), (b, v) in itertools.pairwise(points))


def edge(f, a, b, n):
    h = (b - a) / n
    return h * (sum(f(a + k * h) for k in range(n + 1)) - (f(a) + f(b)) / 2)


def middle(f, a, b, n):
    h = (b - a) / n
    return h * sum(f(a + (2 * k + 1) * h / 2) for k in range(n))


def arcs(f, a, b, n):
    """Simpson's rule with n pieces, two for each parabola."""
    h = (b - a) / n
    return h / 3 * sum((1 if k in (0, n) else 4 if k % 2 else 2) * f(a + k * h) for k in range(n + 1))


def mix(a, b, p: int = 2):
    return b + (b - a) / (2 ** p - 1)


def corner(f, a, b, rounds: int) -> list:
    """The last numbers of all lines of Romberg's table."""
    line = [edge(f, a, b, 2 ** k) for k in range(rounds + 1)]
    out = [line[0]]
    for k in range(1, rounds + 1):
        line = [mix(u, v, 2 * k) for u, v in itertools.pairwise(line)]
        out.append(line[0])
    return out


def legendre(n: int, x: float) -> float:
    return sum(math.comb(n, k) ** 2 * (x - 1) ** (n - k) * (x + 1) ** k for k in range(n + 1)) / 2 ** n


def gauss_places(n: int) -> list:
    """The zeros of the Legendre polynomial, by cutting brackets in half, with weights that are right for the powers."""
    grid = [-1 + k / 500 + 1e-5 for k in range(1000)]
    zeros = []
    for a, b in itertools.pairwise(grid):
        if legendre(n, a) * legendre(n, b) < 0:
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if legendre(n, a) * legendre(n, m) > 0 else (a, m)
            zeros.append((a + b) / 2)
    weights = solve([[Q(z) ** k for z in zeros] + [Q(0 if k % 2 else 2, k + 1)] for k in range(n)])
    return [(z, float(w)) for z, w in zip(zeros, weights, strict=True)]


def gauss(f, a, b, n):
    return (b - a) / 2 * sum(w * f((a + b) / 2 + (b - a) / 2 * x) for x, w in gauss_places(n))


def pieces(f, a, b, room, whole=None) -> list:
    """The adaptive way, by calling itself."""
    m = (a + b) / 2
    one, two = arcs(f, a, b, 2), [arcs(f, a, m, 2), arcs(f, m, b, 2)]
    if abs(sum(two) - one) / 15 <= room * (b - a) / (whole or b - a):
        return [(a, b, sum(two) + (sum(two) - one) / 15)]
    return [*pieces(f, a, m, room, whole or b - a), *pieces(f, m, b, room, whole or b - a)]


SIN, ROOT, OVER, BELL = math.sin, math.sqrt, lambda x: 1 / x, lambda x: math.exp(-x * x)
SQUARE, CUBE, FOURTH = (lambda k: lambda x: x ** k)(2), lambda x: x ** 3, lambda x: x ** 4
HILL, WAVE, NEEDLE = lambda x: 1 / (1 + 25 * x * x), lambda x: math.sin(x) ** 2, lambda x: 1 / (1e-4 + (x - 0.3) ** 2)
FIVE = [Q(k) for k in range(-2, 3)]
PLANT, GAP = [(0, 4), (1, 5), (2, 7), (3, 10)], [(0, 0), (1, 1), (4, 10)]
WATER, ROCKET = [(0, 0), (2, 3), (3, 5), (6, 5), (8, 0)], [(0, 0), (1, 2), (2, 5), (3, 9)]
q = Q
#: The answers, as in test_surface_lessons.
TRUE = {
    48: [ahead(SQUARE, 3, 1), ahead(SQUARE, 3, -1), both(SQUARE, 3, 1), both(CUBE, 2, 1), both(CUBE, q(2), q(1, 10)), Q(42 - 30, 4 - 2), 0.04 / 4, 0.04 / 2, both(lambda x: 2 * x * x - 5 * x + 1, 4, 2)],
    49: [bend(2, 3, 8), bend(10, 7, 4), bend(1, q(3, 2), 3, q(1, 2)), bend(25, 49, 81, 2), bend(1, 0, 1), 0, bend(0, 10, 24), "Colder" if bend(20, 25, 26) < 0 else "Warmer", 0.08 / 4],
    50: [sum(w * y for w, y in zip(counts(FIVE, 1), (3, 5, 0, 7, 9))), sum(w * p ** 4 for p, w in zip(FIVE, counts(FIVE, 1))), sum(w * p for p, w in zip(FIVE, counts(FIVE, 1))), 12 * sum(counts(FIVE, 1)), counts([0, 1], 1)[1], counts([0, 1], 1)[0], 0.0032 / 2 ** 4, 5, counts([0, 1, 2, 3], 1)[3]],
    51: [slope_in(PLANT[:3], 1), slope_in(PLANT[1:], 2), slope_in(PLANT[1:], 3), slope_in(PLANT[:3], 0), slope_in([(k, k * k) for k in (1, 2, 3)], 3), 1, Q(10 - 1, 4 - 1), slope_in(GAP, 1), 2],
    52: [0.01 / 0.1, 0.01 / 0.5, 6 * 0.1 ** 2 / 6, (3 * 0.009) ** (1 / 3), 0.009 / 0.3, 0.3 ** 2 / 6, 8 ** (1 / 3), Q("0.02") / Q("0.01"), Q(0)],
    53: [mix(q(5), q("4.25")), mix(q("2.4"), q("2.2"), 1), mix(q(1), q("2.5"), 4), mix(q("7.9"), q("8.2")) - q("8.2"), mix(q("7.9"), q("8.2")), Q(10 - 6, 6 - 5), math.log2(4), mix(q(6), q(5)), 2 ** 3],
    54: [slants([(2, 4), (5, 6)]), slants([(0, 2), (1, 4), (4, 6)]), slants(list(enumerate([3, 5, 6, 4, 2]))), slants([(Q(k, 2), y) for k, y in enumerate([3, 5, 6, 4, 2])]), slants([(0, 0), (10, 4), (30, 6)]), slants([(0, 60), (2, 60), (3, 0)]),
         "Too small" if slants([(0, 0), (1, 1), (2, 0)]) < 4 / 3 else "Too large", 0.2 * 5, slants([(0, 4), (3, 10)])],
    55: [middle(SQUARE, q(0), q(2), 1), middle(SQUARE, q(0), q(2), 2), edge(SQUARE, q(0), q(2), 1), edge(SQUARE, q(0), q(2), 2), Q(8, 3) - middle(SQUARE, q(0), q(2), 2), edge(SQUARE, q(0), q(2), 2) - Q(8, 3), (5.2 + 4.9) / 2,
         "The middles" if middle(SIN, 0, 3, 1) > 1 - math.cos(3) > edge(SIN, 0, 3, 1) else "The edges", 0.09 / 3 ** 2],
    56: [Q(2 * 6 + 9, 3), Q(6, 6) * (2 + 4 * 5 + 4), arcs(SQUARE, q(0), q(3), 2), arcs(FOURTH, q(0), q(1), 2), 0.008 / 16, Q(3, 3) * (1 + 4 * 2 + 2 * 4 + 4 * 3 + 1), Q(6, 6) * (10 + 4 * 16 + 10), Q(4, 3) * 3 ** 3,
         next(k for k in range(9) if arcs(lambda x: x ** k, q(0), q(1), 2) != Q(1, k + 1)) - 1],
    57: [edge(FOURTH, q(0), q(1), 1), edge(FOURTH, q(0), q(1), 2), arcs(FOURTH, q(0), q(1), 2), arcs(FOURTH, q(0), q(1), 4), corner(FOURTH, q(0), q(1), 2)[2], 4 + 1, 4, 4 ** 3, (5 - q("4.2")) / (q("4.2") - q("3.8"))],
    58: [gauss(SQUARE, -1, 1, 2), gauss(lambda x: 3 * x * x + 5 * x, -1, 1, 2), gauss(FOURTH, -1, 1, 2), Q(8 - 2, 2), Q(8 + 2, 2), gauss(SQUARE, 0, 6, 1), 2 * 5 - 1, next(n for n in range(9) if 2 * n - 1 >= 7), sum(w for _, w in gauss_places(3))],
    59: [0.3 / 15, "Yes" if 0.3 / 15 > 0.01 else "No", 0.08 / 4, 2 * 2, math.log2(64), 2, mix(q("4.7"), q(5), 4), arcs(CUBE, q(1), q(3), 4) - arcs(CUBE, q(1), q(3), 2), 0],
    60: [round(4 / math.sqrt(2), 2), math.isqrt(9), 3 * 2, Q(1, 50), Q(1, 4), (lambda u: u, "u"), "At 1", slants([(0, 0), (1, 1), (Q(3, 2), 0)]), "Yes" if math.exp(-5) < 0.01 else "No"],
    61: [5 ** 3, 5 ** 4, 2 ** 3, round(10000 ** (1 / 4)), 2 * 2 * 1 * 1, Q(1, 2) ** 2 + Q(1, 2), 2 ** 6, round(4 - math.pi, 2), 4 ** 3],
    62: [4 * 0.78, 200 * 0.35, 6 * Q(2 + 5 + 3 + 4, 4), 0.06 / math.sqrt(1600 / 400), 400 * 10 ** 2, 3 * 2 / math.sqrt(900), Q(50 * 71 + 150 * 75, 2000), 2 ** 2, 2 ** 10],
    63: ["Trapezoids", "Gauss", "Darts", "Cut it", "A new letter", "Both sides", 4 * 5, mix(q("6.4"), q("6.1")), next(n for n in range(9) if 2 * n - 1 >= 5)],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    51: [(r"\frac{2}{3} \cdot 2 + \frac{1}{3} \cdot 3.5 = 2.5", slope_in([(0, 0), (1, 2), (3, 9)], 1))],
    53: [(r"1.15 - \frac{0.45}{3} = 1", mix(q("1.6"), q("1.15")))],
    56: [(r"\frac{2}{6} \cdot (0 + 4 \cdot 1 + 8) = 4", Q(2 ** 4, 4))],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def lesson(n: int) -> str:
    return body(LESSONS[n - 48])


def table(n: int, head: str) -> list:
    """The rows of the table that starts like this, as numbers where they are some."""
    lines = lesson(n).splitlines()
    start = next(k for k, line in enumerate(lines) if line.startswith(head))
    out = []
    for line in itertools.takewhile(lambda v: v.startswith("|"), lines[start + 2:]):
        cells = [c.strip().strip("$`").replace("10,000", "10000") for c in line.strip("|").split("|")]
        out.append([float(c) if re.fullmatch(r"-?[\d.]+", c) else c for c in cells])
    return out


def shown(said: float, true: float) -> bool:
    """A rounded number, to as many digits as it shows."""
    digits = max(1, len(f"{said:.12f}".replace(".", "").strip("0")))
    return math.isclose(said, true, rel_tol=0.51 * 10 ** (1 - digits), abs_tol=1e-12)


def all_shown(row, true) -> bool:
    return all(shown(a, abs(b)) for a, b in zip(row, true, strict=True))


def test_the_slopes_of_the_sine():
    true = math.cos(1)
    for h, one, two in table(48, "| Step | Error ahead |"):
        assert all_shown([one, two], [ahead(SIN, 1, h) - true, both(SIN, 1, h) - true])
    for h, said, off in table(49, "| Step | Estimate |"):
        real = use([-1, 0, 1], 2, SIN, 1, h)
        assert round(real, 6) == said and shown(off, abs(real + math.sin(1)))
    errors = [use(p, 1, SIN, 1, 0.1) - true for p in ([0, 1], [-1, 0, 1], [-2, -1, 0, 1, 2])]
    assert all_shown([r[1] for r in table(50, "| Formula | Error |")], errors)
    assert (round(use([-2, -1, 0], 1, SIN, 1, 0.1) - true, 4), round(use([0, 1, 2], 1, SIN, 1, 0.1) - true, 4)) == (0.002, 0.0016)


def test_the_numbers_of_the_stencils():
    assert counts([-1, 0, 1], 2) == [1, -2, 1] and counts([-1, 0, 1], 1) == [Q(-1, 2), 0, Q(1, 2)]
    assert [12 * w for w in counts(FIVE, 1)] == [1, -8, 0, 8, -1] and [2 * w for w in counts([-2, -1, 0], 1)] == [1, -4, 3] and [2 * w for w in counts([0, 1, 2], 1)] == [-3, 4, -1]
    typed = [1, 4, 9, 16, 52, 36, 49]
    assert [r[1] for r in table(49, "| Values | Bend |")] == [bend(*typed[k:k + 3]) for k in range(5)]


def test_the_rocket():
    assert [r[2] for r in table(51, "| Minute | Height |")] == [slope_in(ROCKET[:3], 0), slope_in(ROCKET[:3], 1), slope_in(ROCKET[1:], 2), slope_in(ROCKET[1:], 3)]


def test_rounded_values_have_a_best_step():
    for h, up, down, slope, off in table(52, "| Step | Value ahead |"):
        assert (up, down) == (round(math.sin(1 + h), 3), round(math.sin(1 - h), 3))
        assert math.isclose(slope, (up - down) / (2 * h), rel_tol=1e-9) and shown(off, abs((up - down) / (2 * h) - math.cos(1)))
    total = lambda h: 0.001 / h + h * h / 6  # noqa: E731
    best = min((k / 10000 for k in range(1, 9999)), key=total)
    assert round(best, 3) == 0.144 and round(total(best), 2) == 0.01


def test_the_mixes():
    a, b = both(math.exp, 0, 0.1), both(math.exp, 0, 0.05)
    assert (round(a, 7), round(b, 7), round(mix(a, b), 7)) == (1.0016675, 1.0004167, 0.9999998) and 1900 < (b - 1) / (1 - mix(a, b)) < 2100
    assert math.isclose(mix(a, b), use(FIVE, 1, math.exp, 0, 0.05), rel_tol=1e-12)


def test_the_water():
    parts = [slants([p, r]) for p, r in itertools.pairwise(WATER)]
    assert [r[3] for r in table(54, "| From | Width |")] == parts and sum(parts) == 27 and slants([(0, 1), (3, 4), (6, 5), (9, 2)]) == 31.5


def test_middles_and_edges():
    true = math.log(2)
    for n, e, eo, m, mo in table(55, "| Strips | Edges |"):
        real = edge(OVER, 1, 2, int(n)), middle(OVER, 1, 2, int(n))
        assert (e, m) == tuple(round(v, 6) for v in real) and all_shown([eo, mo], [real[0] - true, true - real[1]]) and 1.9 < (real[0] - true) / (true - real[1]) < 2.2


def test_rombergs_table():
    assert [r[1] for r in table(57, "| Strips | Trapezoids | Mix 1 |")] == [round(edge(OVER, 1, 2, n), 6) for n in (1, 2, 4)]
    assert round(arcs(OVER, 1, 2, 2), 6) == 0.694444 and round(arcs(OVER, 1, 2, 4), 6) == 0.693254 and round(corner(OVER, 1, 2, 2)[2], 6) == 0.693175
    for (n, e, last), true in zip(table(57, "| Strips | Trapezoids | Last corner |"), corner(SIN, 0, math.pi, 4), strict=True):
        assert round(edge(SIN, 0, math.pi, int(n)), 6) == e and round(true, 10 if n == 16 else 7 if n == 8 else 6) == last
    assert round(2 / 3 - edge(ROOT, 0, 1, 16), 4) == 0.0031 and round(2 / 3 - corner(ROOT, 0, 1, 4)[4], 4) == 0.0011


def test_gauss():
    for n, where, weights, power in table(58, "| Places | Where |"):
        found = gauss_places(int(n))
        assert all(math.isclose(float(a), x, abs_tol=6e-5) for a, (x, _) in zip(str(where).replace("−", "-").split(", "), found, strict=True)), n
        assert power == ("x" if n == 1 else f"x^{2 * int(n) - 1}") and math.isclose(sum(w for _, w in found), 2)
        assert not (n == 3) or [Q(w).limit_denominator(50) for _, w in found] == [Q(5, 9), Q(8, 9), Q(5, 9)] and weights
    true = math.sqrt(math.pi) / 2 * math.erf(1)
    for n, *said in table(58, "| Heights | Trapezoids |"):
        n = int(n)
        assert all_shown(said, [edge(BELL, 0, 1, n - 1) - true, arcs(BELL, 0, 1, n - 1) - true, gauss(BELL, 0, 1, n) - true]), n
    assert round(math.e - 1 - gauss(math.exp, 0, 1, 2), 4) == 0.0004 and round(arcs(math.exp, 0, 1, 2) - math.e + 1, 4) == 0.0006


def test_short_pieces_where_it_is_hard():
    found = pieces(ROOT, 0, 1, 1e-4)
    assert len(found) == 9 and found[0][1] == 1 / 256 and found[-1][0] == 0.5
    assert all_shown([r[2] for r in table(59, "| Way | Heights |")], [arcs(ROOT, 0, 1, 36) - 2 / 3, sum(p[2] for p in found) - 2 / 3])
    true = 100 * (math.atan(70) + math.atan(30))
    found = pieces(NEEDLE, 0, 1, 0.01)
    assert round(true, 2) == round(sum(p[2] for p in found), 2) == 309.40 and round(arcs(NEEDLE, 0, 1, 100), 2) == 301.51 and 4 * len(found) + 1 == 153


def test_walls_and_tails():
    wall = lambda x: 1 / math.sqrt(x)  # noqa: E731
    for n, said, off in table(60, "| Strips | Middles |"):
        real = middle(wall, 0, 1, int(n))
        assert round(real, 3) == said and abs(2 - real - off) < 6e-4
    assert round(gauss(abs, -1, 2, 3), 3) == 2.603 and round(middle(lambda u: 1 / (1 + u * u), 0, 1, 3), 4) == 0.7877 and round(math.pi / 4, 4) == 0.7854
    assert math.exp(-10) < 5e-5 and math.erfc(5) < 1e-11
    smooth = middle(lambda u: 2 * math.cos(u * u), 0, 1, 400)
    assert abs(middle(lambda x: math.cos(x) / math.sqrt(x), 0, 1, 200000) - smooth) < 3e-3


def test_boxes_are_mostly_corners():
    share = lambda d: math.pi ** (d / 2) / math.gamma(d / 2 + 1) / 2 ** d  # noqa: E731
    assert (round(100 * share(2)), round(100 * share(3)), round(100 * share(10), 2)) == (79, 52, 0.25) and 2900 < 1e11 / 3.156e7 < 3300


def test_the_darts():
    seed, inside, said = 123456789, 0, {int(n): (v, off) for n, v, off in table(62, "| Darts | Result |")}
    for k in range(1, 10001):
        spot = []
        for _ in "xy":
            seed = seed * 48271 % (2 ** 31 - 1)
            spot.append(seed / (2 ** 31 - 1))
        inside += math.hypot(*spot) < 1
        if k in said:
            p = inside / k
            assert math.isclose(4 * p, said[k][0]) and shown(said[k][1], 4 * math.sqrt(p * (1 - p) / k))
    text = next(p for p in LESSONS if p.name.startswith("62")).read_text(encoding="utf-8")
    drawn = [(hollow, math.hypot(float(x), float(y))) for hollow, x, y in re.findall(r"^(hollow )?point \((.+?), (.+?)\)$", text, re.M)]
    assert len(drawn) == 20 and [bool(h) for h, _ in drawn].count(False) == 16 and all((r > 1) == bool(h) for h, r in drawn)
    spread = math.sqrt(arcs(lambda x: BELL(x) ** 2, 0, 1, 200) - arcs(BELL, 0, 1, 200) ** 2)
    assert spread / 1000 > abs(arcs(BELL, 0, 1, 4) - math.sqrt(math.pi) / 2 * math.erf(1))


def test_the_last_table():
    lines = table(63, "| Rule | ")
    cases = [(BELL, 0, 1, math.sqrt(math.pi) / 2 * math.erf(1)), (ROOT, 0, 1, 2 / 3), (HILL, -1, 1, 2 / 5 * math.atan(5)), (WAVE, 0, math.pi, math.pi / 2)]
    for k, (f, a, b, true) in enumerate(cases):
        found = [edge(f, a, b, 4), middle(f, a, b, 5), arcs(f, a, b, 4), gauss(f, a, b, 5)]
        assert all_shown([r[k + 1] for r in lines], [v - true for v in found]), k


def test_the_curves_in_the_pictures():
    assert at([(1, 1), (Q(3, 2), Q(2, 3)), (2, Q(1, 2))], 3) == 1 - Q(4, 3) + Q(1, 3) * 2 * Q(3, 2)
    cubic = lambda x: x ** 3 - x * x / 2 + 1  # noqa: E731
    p = 1 / math.sqrt(3)
    assert (round(cubic(-p), 4), round(cubic(p), 4), round((cubic(p) - cubic(-p)) / (2 * p), 4)) == (0.6409, 1.0258, 0.3333) and math.isclose(gauss(cubic, -1, 1, 2), 2 - 1 / 3)


def test_the_checks_can_fail():
    for said, true in [("$`8`$", TRUE[48][0]), ("$`\\frac{2}{3}`$", TRUE[50][0]), ("$`1.4`$", TRUE[51][0]), ("No", TRUE[59][1]), ("$`u^2`$", TRUE[60][5]), ("$`0.21`$", TRUE[57][4])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
