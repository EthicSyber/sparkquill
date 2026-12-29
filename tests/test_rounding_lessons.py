"""The lessons about rounding and errors are right: every practice answer and every example is worked out again.

Nothing here uses SparkQuill's math. The small machine is Python's ``decimal`` with a few digits, and the numbers in 64 bits are the ones of the
computer that runs the test.
"""
import decimal
import math
import re
import struct
from fractions import Fraction as Q

import pytest

from .test_math_lessons import NUMERICAL
from .test_surface_lessons import body, check_answers, check_examples, is_right

LESSONS = [p for p in NUMERICAL if int(p.name[:2]) <= 15]
D = decimal.Decimal


class Machine:
    """A few digits, rounded after every step. A half goes away from zero."""

    def __init__(self, digits: int) -> None:
        self.context = decimal.Context(prec=digits, rounding=decimal.ROUND_HALF_UP)

    def __call__(self, x) -> D:
        """A number, as the machine stores it."""
        if isinstance(x, Q):
            return self.context.divide(D(x.numerator), D(x.denominator))
        return self.context.plus(x if isinstance(x, D) else D(str(x)))

    def add(self, *vs) -> D:
        out = self(vs[0])
        for v in vs[1:]:
            out = self.context.add(out, self(v))
        return out

    def sub(self, a, b) -> D:
        return self.context.subtract(self(a), self(b))

    def mul(self, a, b) -> D:
        return self.context.multiply(self(a), self(b))

    def div(self, a, b) -> D:
        return self.context.divide(self(a), self(b))

    def bag(self, *vs) -> list:
        """The sums and what's in Kahan's bag after each number, with a plus for what's missing."""
        total, bag, seen = self(vs[0]), D(0), []
        for v in vs[1:]:
            y = self.add(v, bag)
            new = self.add(total, y)
            bag = self.sub(y, self.sub(new, total))
            total = new
            seen.append((y, total, bag))
        return seen


few = {n: Machine(n) for n in range(2, 9)}


def base_two(x: Q) -> str:
    whole, left, out = int(x), x - int(x), ""
    while left:
        left *= 2
        out += str(int(left))
        left -= int(left)
    return f"`{whole:b}{'.' + out if out else ''}`"


def from_two(text: str) -> float:
    whole, _, tail = text.partition(".")
    return int(whole + tail, 2) / 2 ** len(tail)


def ends_in_two(x: Q) -> str:
    return "Yes" if x.denominator & (x.denominator - 1) == 0 else "No"


def parts(x: float) -> tuple:
    """The sign, the exponent as it's stored, and the digits of a number in 64 bits."""
    bits = f"{struct.unpack('>Q', struct.pack('>d', x))[0]:064b}"
    return bits[0], int(bits[1:12], 2), bits[12:]


def touchy(f, x: float) -> float:
    """The condition number, measured with a small change of x."""
    h = x * 1e-6
    return abs((f(x + h) - f(x - h)) / (2 * h) * x / f(x))


def order(factor: float, by: float = 2) -> float:
    return math.log(factor) / math.log(by)


def horner(x: int, *cs) -> list:
    out = [cs[0]]
    for c in cs[1:]:
        out.append(out[-1] * x + c)
    return out


def chain(n: int, digits: int) -> list:
    """The integrals of x^n e^(x - 1), up from a rounded first one."""
    m = few[digits]
    out = [m("0.63212055882855767")]
    for k in range(1, n + 1):
        out.append(m.sub(1, m.mul(k, out[-1])))
    return out


def integral(n: int, pieces: int = 2000) -> float:
    f = lambda x: x ** n * math.exp(x - 1)  # noqa: E731
    return sum(f((k + 0.5) / pieces) for k in range(pieces)) / pieces


TOY = [m / 4 * 2 ** e for e in range(3) for m in range(4, 8)] + [8]
FOUR, THREE = few[4], few[3]
#: The answers, as in test_surface_lessons.
TRUE = {
    0: ["Neither" if 0.1 + 0.2 != 0.3 else "Both", 3 * 0.33, 1 - 0.99, 3 * 0.667, 6 * 0.17, 6 * 0.17 - 1, 16, 100 * 0.09, 100 * 0.1],
    1: [2, 100 * 2 / 50, 100 * 20 / 1000, 100 * 0.01 / 0.02, 100 * 100 / 200, round(6 / 1440, 3), 5 * 0.02, 8 + 0.1, "The relative error"],
    2: [len("506"), len("7030"), float(few[2]("0.0278")), float(THREE(987654)), float(FOUR(Q(2, 3))), float(THREE("0.99951")), float(few[2](D("2.1") * D("3.45"))), 0.5 / 10000, 0.00031],
    3: [from_two("0.1"), from_two("11.01"), from_two("0.111"), base_two(Q("0.625")), base_two(Q("6.5")), base_two(Q(3, 16)), ends_in_two(Q(7, 20)), ends_in_two(Q(9, 12)), from_two("0.0101")],
    4: [float(FOUR.div(2, 3)), float(FOUR.add(1234, 5.67)), float(FOUR.add(20000, 3)), float(FOUR("3.1416")), float(FOUR.mul("0.001", "0.001")), float(FOUR.add("99.99", "0.02")),
        float(FOUR.mul(FOUR.div(1, 3), 3)), float(FOUR.sub(FOUR.add(FOUR.div(1, 7), 100), 100)), len(TOY)],
    5: [len(parts(1.5)[0]), parts(6.0)[1] - 1023, parts(0.75)[1] - 1023, parts(8.0)[1], 1020 - 1023, struct.unpack(">d", int("1" + "10000000000" + "1" + "0" * 51, 2).to_bytes(8, "big"))[0],
        "Yes" if int(2.0 ** 60) == 2 ** 60 else "No", "Yes" if Q(0.3) == Q(3, 10) else "No", str(1e200 * 1e200)],
    6: [math.ulp(5) / math.ulp(1), math.ulp(0.5) / math.ulp(1), TOY[TOY.index(3) + 1] - 3, TOY[TOY.index(2.5) + 1], math.ulp(2.0 ** 54), "Exact" if int(2.0 ** 53 + 2) == 2 ** 53 + 2 else "Rounded",
        1 + 0.001, 5000 + 1, 2 ** -10],
    7: [round(4.5), round(5.5), float(THREE.add(100, "0.4", "0.4")), float(THREE.add(100, THREE.add("0.4", "0.4"))), float(few[2].mul(few[2].mul(3, "3.5"), 2)), float(few[2].mul(3, few[2].mul("3.5", 2))),
        "Yes", sum(map(round, (0.5, 1.5, 2.5, 3.5))), sum(int(v + 0.5) for v in (0.5, 1.5, 2.5, 3.5))],
    8: [float(FOUR.sub(math.sqrt(102), 10)), len(str(2513 - 2511)), 0.005 + 0.005, 100 * 0.01 / (25.13 - 25.11), float(THREE.sub(1, math.cos(0.05))), float(few[5].sub(math.sqrt(10001), 100)),
        r"In $`\sqrt{x + 1} - \sqrt{x}`$", 16 - 10, 0],
    9: [1 / (math.sqrt(50) - 7), (math.sqrt(9) - math.sqrt(5)) * (math.sqrt(9) + math.sqrt(5)), (25 + math.sqrt(623)) * (25 - math.sqrt(623)), round(25 - math.sqrt(623), 2), lambda x, y: 1 / x - 1 / (x + 1),
        1 / 100 - 1 / 101, 1001 ** 2 - 1000 ** 2, 0.01 ** 2 / 2, "`log1p`"],
    10: [100.9, float(THREE.add(100, "0.3", "0.3", "0.3")), float(THREE.add("0.3", "0.3", "0.3", 100)), *(float(v) for v in (THREE.bag(100, "0.3", "0.3", "0.3")[0][2], THREE.bag(100, "0.3", "0.3", "0.3")[1][0], THREE.bag(100, "0.3", "0.3", "0.3")[1][2])),
         1000 * 0.0001, math.sqrt(100), "The small ones"],
    11: [touchy(lambda x: x * x, 1.7), touchy(lambda x: 1 / x, 1.7), touchy(lambda x: 5 * x, 1.7), touchy(math.exp, 20), touchy(lambda x: x - 2, 2.1), touchy(math.log, math.exp(4)), 3 * 2, 8 - 3,
         r"$`\tan x`$" if touchy(math.tan, 1.57) > touchy(math.sin, 1.57) else r"$`\sin x`$"],
    12: [0.001 * 2 ** 5, next(n for n in range(99) if 0.001 * 2 ** n > 1), 0.1 / 5 ** 3, math.factorial(4), 10 * 9 * 8, round(integral(12) / 12, 3), "Yes" if 0.9 < 1 else "No", "No" if 1.1 > 1 else "Yes", 1],
    13: [round((1.01 ** 2 - 1) / 0.01 - 2, 9), (1.5 ** 2 - 1) / 0.5, (3.1 ** 2 - 9) / 0.1 - 6, (5 * 2.3 - 10) / 0.3, min((k / 1000 for k in range(1, 100)), key=lambda h: h + 0.0001 / h), 0.01 + 0.0001 / 0.01,
         0.001 + 0.0001 / 0.001, 10 ** min((-1, -3, -6), key=lambda k: abs(k - math.log10(math.sqrt(1e-7)))), "A truncation error"],
    14: [5, 5 + 4 + 3 + 2 + 1, horner(2, 1, -2, 4, -5)[-1], horner(-1, 3, 0, -1, 0, 2)[-1], order(0.12 / 0.03), order(0.4 / 0.05), 10 ** 2, 0.6 * 0.01 / 0.1, order(10000, 10)],
    15: ["Yes" if abs(2.0004 - 2) <= 0.001 else "No", "Yes" if math.isclose(1000, 1008, rel_tol=0.01) else "No", "Yes" if math.isclose(1, 1.02, rel_tol=0.01) else "No", str(math.nan + 5), 100 * 60 * 0.001, 3000 * 0.0005,
         math.log2(32767 + 1), next(k for k in range(9, 0, -1) if round(0.74676, k) == round(0.74681, k)), "No"],
}
#: What the text says, as it's written, and what it has to be.
SAID = {
    3: [(r"4 + 1 + \frac{1}{4} + \frac{1}{8} = 5.375", from_two("101.011"))],
    4: [(r"1.234 \cdot 5.678 = 7.006652 \to 7.007", None), (r"25.68 + 0.3333 = 26.0133 \to 26.01", None)],
    14: [("((2x - 6)x + 2)x - 1", lambda x, y: 2 * x ** 3 - 6 * x ** 2 + 2 * x - 1)],
}


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_practice_answer_is_right(path):
    check_answers(path, TRUE[int(path.name[:2])])


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.stem)
def test_every_example_is_right(path):
    n = int(path.name[:2])
    check_examples(path, [s for s in SAID.get(n, ()) if s[1]])
    assert all(tex in body(path) for tex, _ in SAID.get(n, ()))


def number(text: str) -> D:
    return D(text.replace(r"\ldots", "").replace("...", "").strip())


def test_every_arrow_rounds_to_four_digits_or_to_the_ones_in_the_text():
    """``1000.4 \\to 1000``: the number behind an arrow is the one in front of it, rounded."""
    seen = 0
    for path in LESSONS:
        for a, b in re.findall(r"(-?[\d.]+) \\to (-?[\d.]+)", body(path)):
            if path.name.startswith("05"):   # there, an arrow doubles a number
                continue
            seen += 1
            digits = max(1, len(b.replace(".", "").strip("0")))
            assert any(Machine(n)(number(a)) == number(b) for n in range(digits, 6)), (path.stem, a, b)
    assert seen > 12


def lesson(n: int) -> str:
    return body(LESSONS[n])


def rows(text: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("|") and not line.startswith("|---")]


def test_what_python_says():
    """Every line of Python in the lessons, on the computer that runs the test."""
    assert 0.1 + 0.2 == float("0.30000000000000004") and repr(0.1 + 0.2) == "0.30000000000000004"
    assert repr(2.0 ** 53) == repr(2.0 ** 53 + 1) == "9007199254740992.0"
    assert (round(2.5), round(3.5)) == (2, 4) and round(2.675, 2) == 2.67
    total = 0.0
    for _ in range(10):
        total += 0.1
    assert repr(total) == "0.9999999999999999" and math.fsum([0.1] * 10) == 1.0
    assert not 0.1 + 0.2 == 0.3 and math.isclose(0.1 + 0.2, 0.3)
    assert f"{D(0.1)}".startswith("0.1000000000000000055511151231257827") and "0.1000000000000000055511151231257827" in lesson(0) and "0.1000000000000000055511151231257827" in lesson(5)
    assert f"{parts(0.1)[1]:011b}" == "01111111011" and "`01111111011`" in lesson(5)
    assert parts(0.75)[2].count("1") == 1 and f"{parts(0.75)[1]:b}".count("1") == 9
    assert 1 - math.cos(1e-8) == 0 and 1 + 1e-16 == 1


def test_the_stand_ins_for_pi():
    for (said, off, part), value in zip(rows(lesson(1))[1:], (3, 3.14, 22 / 7), strict=True):
        gap = abs(value - math.pi)
        assert float(off) == float(f"{gap:.2g}") and abs(float(part.rstrip("%")) - 100 * gap / math.pi) < 0.05, said


def test_the_table_of_the_stable_and_the_unstable_way():
    up = chain(8, 4)
    for n, machine, true in rows(lesson(12))[1:]:
        n = int(re.sub(r"\D", "", n))
        assert D(machine) == up[n] and float(true) == round(integral(n), 4), n
    down = 0.0
    for n in range(12, 8, -1):
        down = (1 - down) / n
    assert round(down, 4) == 0.1009 and abs(float(up[8]) - integral(8) + 0.8) < 0.04
    for n in range(8):
        for at in re.findall(rf"^point \({n}, (.+)\)$", lesson(12), flags=re.M):
            assert float(at) == round(integral(n), 4)


def test_the_table_of_the_steps():
    m = few[6]
    for h, slope, error in rows(lesson(13))[1:]:
        x = 2 + float(h)
        true = m.div(m.sub(math.sqrt(round(x, 9)), math.sqrt(2)), h)
        assert float(slope) == float(true) and abs(float(error) - abs(float(true) - math.sqrt(1 / 8))) < 0.6 * 10 ** (math.floor(math.log10(float(error))) - 1), h


def test_the_bag_in_the_table():
    steps = FOUR.bag(1000, "0.4", "0.4", "0.4")
    for (_, y, exact, total, bag), (y2, total2, bag2), before in zip(rows(lesson(10))[1:], steps, (1000, 1000, 1001), strict=True):
        assert (D(y.split("=")[-1].strip()), D(total), D(bag)) == (y2, total2, bag2) and D(exact) == before + y2


def test_the_roots_of_the_quadratic():
    root = FOUR(math.sqrt(99))
    assert float(FOUR.add(10, root)) == 19.95 and float(FOUR.sub(10, root)) == 0.05 and float(FOUR.div(1, "19.95")) == 0.05013
    assert round(10 - math.sqrt(99), 6) == 0.050126


def test_the_three_disasters():
    """0.1 with 24 digits in base 2, cut off, as the missile system had it."""
    cut = Q(int(Q(1, 10) * 2 ** 23), 2 ** 23)
    tick = Q(1, 10) - cut
    assert abs(float(tick) - 0.000000095) < 1e-9 and abs(float(tick) * 100 * 3600 * 10 - 0.34) < 0.005
    assert 2 ** 15 - 1 == 32767


def test_the_harmonic_series_stands_still_with_32_bits():
    """The terms stop counting when they're below half a gap: near 15.4 the gap is 2^-20, and the first such term is 1/2^21."""
    total = math.log(2 ** 21) + 0.5772156649
    assert 8 <= total < 16 and abs(total - 15.13) < 0.01 and 1 / 2 ** 21 == 2 ** -20 / 2


def test_the_checks_can_fail():
    for said, true in [("$`0.67`$", TRUE[4][0]), ("`0.11`", TRUE[3][3]), ("Yes", TRUE[3][6]), ("$`21`$", TRUE[7][4]), ("$`0.6`$", TRUE[10][3]), ("$`3`$", TRUE[14][4])]:
        assert not is_right(said, true), said
    assert len(LESSONS) == 16
