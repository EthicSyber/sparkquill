"""The lessons about motion in small steps are right: every practice answer, every table and every example is worked out again.

Nothing here uses SparkQuill's math. The methods are written down once more, for a whole list of letters at once.
"""
import itertools
import math
import re
from fractions import Fraction as Q

import pytest

from .test_bend_lessons import body
from .test_math_lessons import NUMERICAL
from .test_surface_lessons import check_answers, check_examples, is_right

LESSONS = [p for p in NUMERICAL if 64 <= int(p.name[:2]) <= 79]


# --- the methods, once more ---------------------------------------------------------------

def plus(v, h, s):
    return [a + h * b for a, b in zip(v, s, strict=True)]


def mean(weights, slopes):
    return [sum(w * s for w, s in zip(weights, vs, strict=True)) / sum(weights) for vs in zip(*slopes, strict=True)]


def looks(way: str, f, x, v, h) -> list:
    """The slopes that a method looks at."""
    one = f(x, v)
    if way == "Euler":
        return [one]
    if way == "Heun":
        return [one, f(x + h, plus(v, h, one))]
    two = f(x + h / 2, plus(v, h / 2, one))
    if way == "middle":
        return [one, two]
    three = f(x + h / 2, plus(v, h / 2, two))
    return [one, two, three, f(x + h, plus(v, h, three))]


WEIGHTS = {"Euler": [1], "Heun": [1, 1], "middle": [0, 1], "RK4": [1, 2, 2, 1]}


def walk(way: str, f, x, v, h, n: int) -> list:
    """All states on the way."""
    out = [list(v)]
    for k in range(n):
        out.append(plus(out[-1], h, mean(WEIGHTS[way], looks(way, f, x + k * h, out[-1], h))))
    return out


def one(way: str, f, x, y, h, n: int = 1):
    """The value at the end, for one letter."""
    return walk(way, lambda a, v: [f(a, v[0])], x, [y], h, n)[-1][0]


def hop(push, x, v, h):
    v += h / 2 * push(x)
    x += h * v
    return x, v + h / 2 * push(x)


def speed_first(push, x, v, h):
    v += h * push(x)
    return x + h * v, v


def swing(degrees: float) -> float:
    """The time for one swing of a meter, as an integral over the angle, with the middles of many strips."""
    k = math.sin(math.radians(degrees) / 2)
    n = 2000
    return 4 / math.sqrt(9.81) * sum(math.pi / 2 / n / math.sqrt(1 - (k * math.sin((j + 0.5) * math.pi / 2 / n)) ** 2) for j in range(n))


def rod(v: list, r, n: int = 1) -> list:
    for _ in range(n):
        v = [v[0], *(b + r * (a - 2 * b + c) for a, b, c in zip(v, v[1:], v[2:])), v[-1]]
    return v


def lorenz(_, v):
    x, y, z = v
    return [10 * (y - x), x * (28 - z) - y, x * y - 8 / 3 * z]


def chaos(x, n: int = 1):
    for _ in range(n):
        x = 4 * x * (1 - x)
    return x


def ill(b, g):
    return lambda _, v: [-b * v[0] * v[1], b * v[0] * v[1] - g * v[1]]


q = Q
ITSELF, SUM, COFFEE = lambda _, y: y, lambda x, y: x + y, lambda _, y: Q(-1, 10) * (y - 20)
SPRING = lambda _, v: [v[1], -v[0]]  # noqa: E731
STEEP = lambda x, y: -50 * (y - math.cos(x))  # noqa: E731
FOXES = lambda _, v: [Q(1, 2) * v[0] - Q(1, 100) * v[0] * v[1], Q(2, 1000) * v[0] * v[1] - Q(4, 10) * v[1]]  # noqa: E731
ISLAND = lambda _, v: [0.8 * v[0] - 0.04 * v[0] * v[1], 0.01 * v[0] * v[1] - 0.6 * v[1]]  # noqa: E731
TANK = lambda _, y: 5 - Q(4, 100) * y  # noqa: E731
TWICE = looks("RK4", lambda _, v: [2 * v[0]], q(0), [q(1)], q(1, 2))
SOON = walk("Euler", SPRING, 0, [q(1), q(0)], q(1, 2), 2)
FIRST = list(itertools.accumulate(range(2), lambda s, _: speed_first(lambda x: -x, *s, q(1, 2)), initial=(q(2), q(0))))
JUMP = hop(lambda x: -x, q(1), q(0), q(1))
back = lambda k, goal, y, h: (y + h * k * goal) / (1 + h * k)  # noqa: E731
#: The answers, as in test_surface_lessons.
TRUE = {
    64: [one("Euler", lambda _, y: -y / 2, 0, q(100), q(1)), one("Euler", lambda _, y: -y / 2, 0, q(100), q(1), 2), one("Euler", lambda x, _: 2 * x, q(1), q(1), q(1, 2), 2),
         one("Euler", TANK, 0, q(300), q(1)), one("Euler", TANK, 0, q(300), q(1), 2), Q(5) / Q(4, 100), q("1.2") / 4, q(3) / q("0.05"), f"{int(q(3) / q('0.05'))} times"],
    65: [one("Euler", ITSELF, 0, q(1), q(1)), looks("Heun", lambda _, v: v, 0, [q(1)], q(1))[1][0], one("Heun", ITSELF, 0, q(1), q(1)), one("middle", ITSELF, 0, q(1), q(1)), one("Heun", lambda x, _: 2 * x, q(0), q(0), q(2)),
         one("Heun", lambda _, y: -2 * y, 0, q(8), q(1, 2)), one("middle", lambda x, y: x * y, q(0), q(2), q(1)), q("0.08") / 4 ** 2, 2 * 40],
    66: [*(s[0] for s in TWICE), round(one("RK4", lambda _, y: 2 * y, q(0), q(1), q(1, 2)), 3), 10 + q("0.6") * mean([1, 2, 2, 1], [[q(s)] for s in (3, 4, 4, 5)])[0], q("0.0032") / 2 ** 4, 4 * 25, "Simpson"],
    67: [q("5.6") - q("5.2"), 2 * q("5.6") - q("5.2"), (q("3.13") - q("3.1")) / 3, q("3.13") + q("0.01"), (q("2.03") - q("2.0015")) / 15, 3 - 1, math.log2(Q(8 - 6, 6 - 5)), math.log2((q("3.4") - q("1.8")) / (q("1.8") - q("1.7"))), 10000 ** (1 / 4)],
    68: [q("0.1") / 2 * (5 - 3), "No" if q("0.1") > q("0.025") else "Yes", 0.2 * math.sqrt(0.025 / 0.1), 0.9 * 0.2 * math.sqrt(0.025 / 0.1), 0.9 * 0.2 * math.sqrt(0.01 / 0.0025), f"{math.isqrt(100)} times", 2 * (20 + 3), "Close to the sun", 0],
    69: [(lambda y, v: -9 * y, "yv"), (lambda y, v: -(5 * v + 6 * y), "yv"), 3, 2 * 2, 3 * 2 * 3, *(walk("Euler", lambda _, v: [v[1], -2], 0, [0, 6], 1, n)[-1][0] for n in (1, 2)), 6 * 2 - Q(2, 2) * 2 ** 2, math.sqrt(10 / 0.4)],
    70: [SOON[1][0], SOON[2][0], SOON[1][0] ** 2 + SOON[1][1] ** 2, SOON[2][0] ** 2 + SOON[2][1] ** 2, 1 + q("0.2") ** 2, f"{1 / 2 ** 2}%", 1 / (1 + q("0.5") ** 2), "It fades", 3],
    71: [FIRST[1][1], FIRST[1][0], FIRST[2][0], JUMP[0], JUMP[1], "Once", q("0.04") / 4, "The leapfrog", "RK4"],
    72: [Q(1, 2 ** 2), 1 / Q(1, 2) ** 2, "Straight down", (-125 * Q(3, 5 ** 3), -125 * Q(4, 5 ** 3)), Q(1, 2) - 1, "Yes" if 1.5 ** 2 / 2 < 1 else "No", 4 ** 1.5, 3 * 4, "At its farthest"],
    73: [(lambda x: -4 * math.sin(x), "x"), (lambda x: -4 * x, "x"), math.sqrt(4), (1 + q("0.8")) / 2, round(math.sqrt(0.8), 3), q("1.8") / q("0.9"), "Too slow" if swing(30) > swing(5) else "Too fast", "At the bottom", "It gets longer"],
    74: [1 - q("0.25") * 4, 1 - q("0.75") * 4, Q(2, 4), 1 / (1 + q("0.75") * 4), back(4, 0, q(8), q("0.25")), one("Euler", lambda _, y: -10 * (y - 3), 0, q(13), q("0.1")), back(10, 3, q(13), q("0.1")), f"{int(2 / q('0.1'))} minutes", "No"],
    75: [q("0.5") / q("0.01"), q("0.4") / q("0.002"), *FOXES(0, [100, 60]), walk("Euler", FOXES, 0, [100, 60], 1, 1)[1][0], walk("Euler", FOXES, 0, [100, 0], 1, 1)[1][0], q("0.5") / q("0.002"), q("0.4") / q("0.01"), "The one from year 5"],
    76: [q("0.5") / q("0.1"), f"{100 * q('0.1') / q('0.5')}%", f"{100 - 100 * q('0.1') / q('0.5')}%", Q(1, 5), ill(q("0.5"), q("0.1"))(0, [q("0.9"), q("0.1")])[1],
         *reversed(walk("Euler", ill(q("0.5"), q("0.1")), 0, [q("0.9"), q("0.1")], 1, 1)[1]), q("0.8") * q("0.1"), f"{100 - 30 - 15}%"],
    77: [rod([20, 40, 80], q("0.25"))[1], rod([20, 40, 80], q("0.5"))[1], rod([100, 0, 0, 0], q("0.1"))[1], rod([100, 0, 0, 0], q("0.1"), 2)[2], 100 - Q(80, 4), "It doesn't" if rod([10, 20, 30], q("0.3"))[1] == 20 else "", "No", 3 ** 2, 3 * 3 ** 2],
    78: [chaos(q("0.1")), chaos(q("0.1"), 2), "It stays" if chaos(q("0.75")) == q("0.75") else "", "It goes to 1, then to 0, and stays" if [chaos(q("0.5"), n) for n in (1, 2, 3)] == [1, 0, 0] else "", f"After {round(2 * math.log10(1 / 0.0001))} days", 2 * math.log10(100), 2 ** 10, 0, "To see how sure"],
    79: ["The leapfrog", "Backward Euler", "Steps that fit", "RK4", "RK4", "The model", "There's a mistake", "The rounding", "The state"],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    64: [(r"20 + 60 e^{-1} \approx 42.07", 20 + 60 / math.e)],
    65: [(r"2e - 2 \approx 3.44", 2 * math.e - 2)],
    66: [(r"\frac{1 + 2 \cdot 1.5 + 2 \cdot 1.75 + 2.75}{6} = \frac{10.25}{6} \approx 1.7083", one("RK4", ITSELF, 0, q(1), q(1)) - 1)],
    72: [(r"5.2^{1.5} \approx 11.86", 5.2 ** 1.5)],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    check_examples(path, SAID.get(int(path.name[:2]), ()))


def lesson(n: int) -> str:
    return body(LESSONS[n - 64])


def picture(n: int) -> str:
    return re.search(r"```graph\n(.+?)```", LESSONS[n - 64].read_text(encoding="utf-8"), re.S)[1]


def cell(text: str):
    text = text.strip().strip("$`").replace("−", "-").removesuffix("%").removesuffix("°").removesuffix(" s")
    return float(text) if re.fullmatch(r"-?[\d.]+", text) else text


def table(n: int, head: str) -> list:
    """The rows of the table that starts like this, as numbers where they are some."""
    lines = lesson(n).splitlines()
    start = next(k for k, line in enumerate(lines) if line.startswith(head))
    return [[cell(c) for c in line.strip("|").split("|")] for line in itertools.takewhile(lambda v: v.startswith("|"), lines[start + 2:])]


def shown(said: float, true: float) -> bool:
    """A rounded number, to as many digits as it shows."""
    digits = max(1, len(f"{abs(said):.12f}".replace(".", "").strip("0")))
    return math.isclose(said, true, rel_tol=0.51 * 10 ** (1 - digits), abs_tol=1e-12)


def all_shown(row, true) -> bool:
    return all(shown(a, abs(b)) for a, b in zip(row, true, strict=True))


def drawn(n: int, kind: str = "segment") -> list:
    """The points where the straight pieces of a picture start and end."""
    lines = re.findall(rf"^{kind} \((\S+), (\S+)\) \((\S+), (\S+)\)$", picture(n), re.M)
    return [tuple(map(float, line)) for line in lines]


def test_the_coffee():
    way = walk("Euler", lambda x, v: [COFFEE(x, v[0])], 0, [q(80)], q(2), 5)
    for (minute, warm, *change), (y,) in zip(table(64, "| Minute | Temperature |"), way, strict=True):
        assert math.isclose(warm, y) and (minute == 10 or [math.isclose(c, COFFEE(0, y) * w) for c, w in zip(change, (1, 2), strict=True)] == [True, True])
    true = 20 + 60 / math.e
    for n, y, off in table(64, "| Steps | After 10 minutes |"):
        real = float(one("Euler", COFFEE, 0, q(80), 10 / q(int(n)), int(n)))
        assert round(real, 2) == y and shown(off, true - real)
    assert [math.isclose(b, float(y[0]), abs_tol=1e-4) for (_, _, _, b), y in zip(drawn(64), way[1:], strict=True)] == [True] * 5


def test_the_race():
    true = 2 * math.e - 2
    for n in (65, 66):
        for count, *said in table(n, "| Looks | Euler"):
            ways = [("Euler", 1), ("Heun", 2), ("RK4", 4)][:len(said)]
            assert all_shown(said, [one(w, SUM, 0, 1, each / count, int(count / each)) - true for w, each in ways]), count
    assert one("Heun", SUM, 0, q(1), q(1)) == one("middle", SUM, 0, q(1), q(1)) == 3
    assert [s[0] for s in looks("RK4", lambda _, v: v, 0, [q(1)], q(1))] == [r[3] for r in table(66, "| Look | Place |")]
    assert one("RK4", ITSELF, 0, q(1), q(1)) == sum(Q(1, math.factorial(k)) for k in range(5))


def test_two_runs_tell_the_error():
    warm = lambda way, n: float(one(way, COFFEE, 0, q(80), 10 / q(n), n))  # noqa: E731
    true = 20 + 60 / math.e
    assert (round(warm("Euler", 10), 2), round(warm("Euler", 20), 2), round(true - warm("Euler", 20), 2)) == (40.92, 41.51, 0.56)
    a, b = warm("RK4", 5), warm("RK4", 10)
    assert (round(a, 6), round(b, 6), round(a - b, 6)) == (42.073114, 42.072786, 0.000328) and round((a - b) / 15, 5) == round(b - true, 5) == 0.00002


def test_steps_that_fit():
    f = lambda x, v: [-20 * (v[0] - math.cos(x))]  # noqa: E731
    true = lambda x: (400 * math.cos(x) + 20 * math.sin(x) - 400 * math.exp(-20 * x)) / 401  # noqa: E731
    x, y, h, kept, lost, worst = 0.0, 0.0, 0.3, [], 0, 0.0
    while x < 3 - 1e-9:
        h = min(h, 3 - x)
        a, b = (s[0] for s in looks("Heun", f, x, [y], h))
        guess = h / 2 * abs(b - a)
        if guess <= 0.01:
            x, y = x + h, y + h * (a + b) / 2
            kept.append(h)
            worst = max(worst, abs(y - true(x)))
        else:
            lost += 1
        h *= min(2, max(0.2, 0.9 * math.sqrt(0.01 / guess)))
    assert (len(kept), lost, round(kept[0], 3)) == (52, 4, 0.006) and 0.07 < sorted(kept)[35] < 0.09 and 0.0045 < worst < 0.005
    equal = lambda n: max(abs(v[0] - true(3 * k / n)) for k, v in enumerate(walk("Heun", f, 0, [0], 3 / n, n)))  # noqa: E731
    assert equal(230) > worst > equal(250)


def test_the_falls():
    for (t, h, v, dh, dv), state in zip(table(69, "| Time | Height |"), walk("Euler", lambda _, v: [v[1], -10], 0, [20, 0], 0.5, 4), strict=True):
        assert [h, v] == state and (t == 2 or (dh, dv) == (v / 2, -5))
    way = walk("RK4", lambda _, v: [v[1], -9.81 + 0.25 * v[1] ** 2], 0, [20, 0], 0.001, 2000)
    assert round(way[-1][0], 2) == 10.24 and round(math.sqrt(9.81 / 0.25), 1) == 6.3 and math.isclose(way[-1][0], 20 - 4 * math.log(math.cosh(1.5660 * 2)), abs_tol=1e-3)


def test_the_spring():
    way = walk("Euler", SPRING, 0, [1, 0], 0.3, 21)
    assert all(math.dist(p[2:], v) < 1e-4 for p, v in zip(drawn(70), way[1:], strict=True)) and round(math.hypot(*way[-1]), 1) == 2.5
    assert [[r[1], r[2]] for r in table(70, "| Step | Energy")] == [[1 + h * h, round((1 + h * h) ** 100, 1 if h == 0.1 else 2)] for h in (0.1, 0.01)]
    h = 0.1
    assert math.isclose(1 - sum(a * a for a in walk("RK4", SPRING, 0, [1, 0], h, 1)[1]), h ** 6 / 72, rel_tol=0.01)


def test_speed_first():
    x, v = q(1), q(0)
    for _ in range(20):
        x, v = speed_first(lambda p: -p, x, v, q(1, 2))
        assert x * x + v * v - x * v / 2 == 1
    h, rows = 2 * math.pi / 20, table(71, "| Method | After 10 turns |")
    for name, first, second in rows:
        for said, n in ((first, 200), (second, 2000)):
            x, v = 1.0, 0.0
            for _ in range(n):
                if name in ("Speed first", "Leapfrog"):
                    x, v = (speed_first if name == "Speed first" else hop)(lambda p: -p, x, v, h)
                else:
                    x, v = walk(name, SPRING, 0, [x, v], h, 1)[1]
                if x * x + v * v > 1e12:
                    break
            assert "runs away" == said if x * x + v * v > 1e12 else shown(abs(said), abs(x * x + v * v - 1) / 2) and (said > 0) == (x * x + v * v > 1), (name, n)
    x, v, worst = 1.0, 0.0, 0.0
    for _ in range(20000):
        x, v = hop(lambda p: -p, x, v, h)
        worst = max(worst, abs(x * x + v * v - 1) / 2)
    assert 0.0123 < worst < 0.0124


def test_the_planets():
    pull = lambda _, s: [s[2], s[3], *(-a / math.hypot(s[0], s[1]) ** 3 for a in s[:2])]  # noqa: E731
    for speed in (0.8, 1.2):
        size = 1 / (2 - speed ** 2)
        turn = 2 * math.pi * size ** 1.5
        way = walk("RK4", pull, 0, [1, 0, 0, speed], turn / 4000, 4000)
        assert math.dist(way[-1], way[0]) < 1e-5 and math.isclose(way[2000][0], -speed ** 2 / (2 - speed ** 2), abs_tol=1e-5)
    assert -0.05 * 0.1 + 1 == 0.995


def test_the_pendulum():
    small = 2 * math.pi / math.sqrt(9.81)
    for angle, time, longer in table(73, "| Angle | Time"):
        assert round(swing(angle), 3) == time and shown(longer, 100 * (swing(angle) / small - 1))
    assert round(small, 3) == 2.006 and round((1 - small / swing(30)) * 24 * 60) == 25
    a, b = 1.0, math.cos(math.pi / 4)
    for _, *said in table(73, "| Round | Mean |"):
        assert said == [round(a, 8), round(b, 8)]
        a, b = (a + b) / 2, math.sqrt(a * b)
    assert math.isclose(small / a, swing(90), rel_tol=1e-9)
    # The picture is a sum of waves. It has to follow the rule for the angle.
    waves = [(float(s + a), float(w)) for s, a, w in re.findall(r"([+-]? ?)([\d.]+)cos\(([\d.]+)x\)", next(line for line in picture(73).splitlines() if line.startswith("y = ")).replace("- ", "-").replace("+ ", "+"))]
    way = walk("RK4", lambda _, v: [v[1], -9.81 * math.sin(v[0])], 0, [math.radians(170), 0], 0.005, 1200)
    assert len(waves) == 6 and all(abs(math.degrees(v[0]) - sum(a * math.cos(w * 0.005 * k) for a, w in waves)) < 1 for k, v in enumerate(way))


def test_the_stiff_one():
    way = [v[0] for v in walk("Euler", lambda x, v: [STEEP(x, v[0])], 0, [0], 0.1, 10)]
    assert [round(v) for v in (*way[:6], way[-1])] == [0, 5, -15, 65, -255, 1026, -1049205]
    y = 0
    for k in range(10):
        y = back(50, math.cos((k + 1) / 10), y, 0.1)
    true = (2500 * math.cos(1) + 50 * math.sin(1)) / 2501
    assert round(y, 3) == 0.556 and round(true, 3) == 0.557
    grow = lambda z: 1 + z + z * z / 2 + z ** 3 / 6 + z ** 4 / 24  # noqa: E731
    assert abs(grow(-2.78)) < 1 < abs(grow(-2.79)) and all(abs(1 + z + z * z / 2) < 1 for z in (-1.99, -1, -0.01)) and 1 + -2.01 + 2.01 ** 2 / 2 > 1


def test_the_foxes():
    way = walk("RK4", ISLAND, 0, [80, 15], 0.01, 1000)
    assert [[round(v) for v in way[int(100 * year)]] for year, *_ in table(75, "| Year | Rabbits |")] == [r[1:] for r in table(75, "| Year | Rabbits |")]
    assert math.dist(way[920], way[0]) < 0.3 and ISLAND(0, [60, 20]) == pytest.approx([0, 0])
    ring = re.search(r"^curve \((.+), (.+)\) for t", picture(75), re.M)
    for part, k in ((1, 0), (2, 1)):
        total = lambda t: float(re.match(r"[\d.]+", ring[part])[0]) + sum((-1 if s == "-" else 1) * float(a) * getattr(math, fn)((int(m or 1)) * t) for s, a, fn, m in re.findall(r"([+-]) ([\d.]+)(cos|sin)\((\d*)t\)", ring[part]))  # noqa: E731, B023
        assert all(abs(total(2 * math.pi * j / 919.65) - way[j][k]) < 1.2 for j in range(0, 920, 20))


def test_the_epidemics():
    for b, spread, top, day, all_ill in table(76, "| $`b`$ | $`R`$ |"):
        way = walk("RK4", ill(b, 0.1), 0, [0.999, 0.001], 0.1, 4000)
        peak = max(range(len(way)), key=lambda k: way[k][1])
        assert (round(b / 0.1), round(100 * way[peak][1]), round(peak / 10), round(100 * (1 - way[-1][0]))) == (spread, top, day, all_ill)
        assert abs(way[peak][0] - 0.1 / b) < 0.01


def test_the_rods():
    rows = table(77, "| Step |")
    assert [r[1:] for r in rows] == [rod([100, 0, 0, 0, 0], 0.25, n) for n in (0, 1, 2)] + [[round(v, 6) for v in rod([100, 0, 0, 0, 0], 0.25, 500)]]
    assert rod([0, 100, 0], 1)[1] == -100 and max(rod([0, 0, 100, 0, 0], 1, 6)) > 5000
    long, pieces = [100] + [0] * 7 + [20], drawn(77)
    for i, n in enumerate((3, 20, 60)):
        assert all(math.isclose(p[3], v, abs_tol=1e-3) for p, v in zip(pieces[8 * i:8 * i + 8], rod(long, 0.25, n)[1:], strict=True))


def test_the_tiny_push():
    a, b = walk("RK4", lorenz, 0, [1, 1, 1], 0.01, 3000), walk("RK4", lorenz, 0, [1 + 1e-6, 1, 1], 0.01, 3000)
    for time, said in table(78, "| Time | Gap"):
        assert shown(said, math.dist(a[int(100 * time)], b[int(100 * time)])), time
    assert [round(chaos(0.3, n), 4) for n in (1, 2, 3)] == [0.84, 0.5376, 0.9943] and abs(chaos(0.3, 8) - chaos(0.301, 8)) > 0.2
    c = walk("RK4", lorenz, 0, [1.001, 1, 1], 0.01, 2300)
    for kind, way in (("segment", a), ("dashed segment", c)):
        assert all(math.isclose(y, way[round(100 * x)][0], abs_tol=1e-3) for _, _, x, y in drawn(78, kind))


def test_the_checks_can_fail():
    for said, true in [("$`51`$", TRUE[64][0]), ("$`3.6`$", TRUE[66][2]), ("Yes", TRUE[68][1]), ("$`9y`$", TRUE[69][0]), ("$`(3, -4)`$", TRUE[72][3]), ("21%", TRUE[76][1])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
