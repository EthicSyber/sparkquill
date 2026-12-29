"""The math tools for rounding and errors, against Python's decimals, its numbers in 64 bits, and mathematics that's true for any numbers."""
import decimal
import math
import random
import struct
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathDomainError, MathError, MathLimitError, MathShapeError, MathSyntaxError
from sparkquill.mathkit import run
from sparkquill.mathkit import precise as pr

from .test_rounding_lessons import D, Machine, few, touchy

SEEDS = range(25)
FINE = decimal.Context(prec=70)


def plain(text: str) -> str:
    """``3.1*10^(-9)`` and ``2^(-43)`` as numbers that Python reads."""
    return text.replace("*10^(", "e").replace("*10^", "e").replace(")", "").replace("(", "")


def number(line: str) -> D:
    text = run(line).text
    if text.startswith("2^"):
        return FINE.power(D(2), int(text[2:].strip("()")))
    return FINE.divide(*map(D, text.split("/"))) if "/" in text else D(plain(text))


def some(rng: random.Random) -> str:
    return rng.choice([f"{rng.randint(0, 999)}.{rng.randint(1, 9999)}", f"0.{rng.randint(1, 99999):05d}", str(rng.randint(1, 99999)), f"-{rng.randint(1, 50)}.{rng.randint(1, 99)}"])


# --- values with many digits -----------------------------------------------------------

def test_pi_and_e_have_all_their_digits():
    assert run("precisely(pi, 50)").text == "3.1415926535897932384626433832795028841971693993751"
    assert run("precisely(e, 40)").text == "2.718281828459045235360287471352662497757"


@pytest.mark.parametrize("seed", SEEDS)
def test_values_agree_with_pythons_decimals(seed):
    """Roots, powers of e, logarithms and powers, with 40 digits."""
    x = D(random.Random(seed).randint(1, 10 ** 6)) / 1000
    for line, true in [(f"sqrt({x})", FINE.sqrt(x)), (f"exp({x / 100})", FINE.exp(x / 100)), (f"ln({x})", FINE.ln(x)), (f"({x})^1.7", FINE.power(x, D("1.7")))]:
        got = number(f"precisely({line}, 40)")
        assert abs(got - true) <= abs(true) * D("1e-39"), line


@pytest.mark.parametrize("seed", SEEDS)
def test_sines_and_tangents_fit_together(seed):
    x = Q(random.Random(seed).randint(1, 5000), 777)
    s, c = pr.sin(x), pr.cos(x)
    tiny = Q(1, 10 ** 50)
    assert abs(s * s + c * c - 1) < tiny and abs(pr.WORK["tan"](x) - s / c) < tiny * (1 + abs(s / c))
    assert abs(float(s) - math.sin(x)) < 1e-14 and abs(pr.sin(2 * x) - 2 * s * c) < tiny
    assert abs(pr.exp(pr.ln(x)) - x) < tiny * 10 and abs(pr.WORK["tan"](pr.WORK["atan"](x)) - x) < tiny * 10 ** 4
    assert abs(pr.WORK["sinh"](x) ** 2 - pr.WORK["cosh"](x) ** 2 + 1) < Q(1, 10 ** 48) * pr.WORK["cosh"](x) ** 2


# --- rounding and errors ---------------------------------------------------------------

@pytest.mark.parametrize("seed", SEEDS)
def test_rounding_is_the_same_as_pythons(seed):
    rng = random.Random(seed)
    x, n = some(rng), rng.randint(1, 8)
    assert number(f"sigfigs({x}, {n})") == Machine(n)(x)


@pytest.mark.parametrize("seed", SEEDS)
def test_errors(seed):
    rng = random.Random(seed)
    a, b = D(some(rng)), D(some(rng))
    off = number(f"offby({a}, {b})")
    assert off == abs(a - b)
    part = float(number(f"relerror({a}, {b})"))
    assert abs(part - float(abs(a - b) / abs(b))) <= 1e-9 * part


def test_the_digits_that_are_right():
    right = lambda line: run(line).table["rows"][-1][1]  # noqa: E731
    assert [right(f"offby({v}, pi)") for v in ("3", "3.1", "3.14", "3.142", "22/7", "355/113")] == ["1", "2", "3", "4", "3", "7"]
    assert right("offby(2, 2)") == "all" and right("offby(5, -5)") == "0"


# --- base 2 and 64 bits ----------------------------------------------------------------

@pytest.mark.parametrize("seed", SEEDS)
def test_there_and_back_in_base_two(seed):
    rng = random.Random(seed)
    v = Q(rng.randint(-10 ** 6, 10 ** 6), 2 ** rng.randint(0, 12))
    text = run(f"binary({v})").text
    assert Q(run(f"frombinary({text})").text) == v
    whole, _, tail = text.lstrip("-").partition(".")
    assert int(whole + tail, 2) == abs(v) * 2 ** len(tail)


@pytest.mark.parametrize("seed", SEEDS)
def test_digits_that_never_end_are_right_as_far_as_they_go(seed):
    rng = random.Random(seed)
    v = Q(rng.randint(1, 99), rng.choice([3, 5, 7, 9, 10, 11, 13]))
    text = run(f"binary({v}, 30)").text
    whole, _, tail = text.rstrip("…").partition(".")
    if text.endswith("…"):
        assert len(tail) == 30
    assert 0 <= v - Q(int(whole + tail, 2), 2 ** len(tail)) < Q(1, 2 ** 30)
    repeated = run(f"binary({v})")
    if repeated.text.endswith("…"):
        block = repeated.note.split()[2]
        shown = repeated.text.rstrip("…").partition(".")[2]
        assert (shown + block * 30)[:30] == tail or shown.endswith(block)
        assert v * (2 ** len(block) - 1) * 2 ** len(repeated.table["rows"]) == int(v * (2 ** len(block) - 1) * 2 ** len(repeated.table["rows"]))


@pytest.mark.parametrize("seed", SEEDS)
def test_stored_numbers_are_the_ones_of_this_computer(seed):
    rng = random.Random(seed)
    x = rng.choice([some(rng), f"{rng.randint(1, 99)}*10^{rng.randint(-30, 30)}", f"{rng.randint(1, 99)}/{rng.randint(1, 99)}"])
    value = Q(*map(int, x.split("/"))) if "/" in x else Q(D(plain(x)))
    mine = float(value)
    a = run(f"stored({x})")
    if "Only the first" not in a.note:
        assert D(plain(a.text)) == D(mine)
    bits = f"{struct.unpack('>Q', struct.pack('>d', mine))[0]:064b}"
    assert "".join(row[1].replace(" ", "") for row in a.table["rows"]) == bits
    assert (Q(mine) == value) == ("exactly" in a.note)
    assert float(number(f"spacing({x})")) == math.ulp(mine)


# --- few digits ------------------------------------------------------------------------

@pytest.mark.parametrize("seed", SEEDS)
def test_few_digits_work_like_a_machine_with_few_digits(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 8)
    m = few[n]
    a, b, c = (str(rng.randint(1, 9999) / 10 ** rng.randint(0, 3)) for _ in range(3))
    root = lambda x: m(FINE.sqrt(D(m(x))))  # noqa: E731
    cases = [(f"{a} + {b} - {c}", m.sub(m.add(a, b), c)), (f"{a}*{b}/{c}", m.div(m.mul(a, b), c)), (f"sqrt({a}) - sqrt({b})", m.sub(root(a), root(b))), (f"({a} + {b})*({a} - {c})", m.mul(m.add(a, b), m.sub(a, c)))]
    for line, true in cases:
        assert number(f"fewdigits({line}, {n})") == true, line


def test_letters_get_their_values():
    assert run("fewdigits(x^2 - y, 4, x = 1.41, y = 2)").text == run("fewdigits(1.41^2 - 2, 4)").text
    with pytest.raises(MathSyntaxError, match="value of y"):
        run("fewdigits(x + y, 3, x = 1)")


@pytest.mark.parametrize("seed", SEEDS)
def test_three_ways_to_add(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 5)
    m = few[n]
    vs = [str(rng.randint(-9999, 9999) / 100) for _ in range(rng.randint(2, 9))]
    rows = run(f"addup([{', '.join(vs)}], {n})").table["rows"]
    stored = [m(v) for v in vs]
    said = [D(plain(r[1])) for r in rows]
    assert said[0] == m.add(*vs) and said[1] == m.add(*sorted(stored, key=abs)) and said[2] == m.bag(*vs)[-1][1]
    assert "…" in rows[3][1] or said[3] == sum(stored)


def test_kahans_correction_beats_the_plain_sum():
    plainly, small, corrected = (float(r[2]) for r in run(f"addup([1000{', 0.4' * 30}], 4)").table["rows"][:3])
    assert plainly == 12 and corrected == 0 and small == 0


# --- how errors grow -------------------------------------------------------------------

@pytest.mark.parametrize("f, work", [("x^3", lambda x: x ** 3), ("sqrt(x)", math.sqrt), ("ln(x)", math.log), ("e^x", math.exp), ("1/(1 - x)", lambda x: 1 / (1 - x)), ("sin(x)", math.sin), ("x^2 - 2x + 3", lambda x: x * x - 2 * x + 3)])
def test_the_condition_number_is_what_a_small_change_does(f, work):
    for x in ("1.5", "2.3", "4"):
        a = run(f"decimal(condition({f}, {x}))").text
        assert abs(float(D(plain(a))) - touchy(work, float(x))) < 1e-4 * (1 + touchy(work, float(x))), (f, x)


@pytest.mark.parametrize("seed", SEEDS)
def test_horner(seed):
    rng = random.Random(seed)
    cs, x = [rng.randint(-9, 9) for _ in range(rng.randint(2, 6))], rng.randint(-5, 5)
    cs[0] = cs[0] or 1
    line = " + ".join(f"({c})*x^{len(cs) - 1 - i}" for i, c in enumerate(cs))
    a = run(f"horner({line}, {x})")
    assert int(a.text) == sum(c * x ** (len(cs) - 1 - i) for i, c in enumerate(cs))
    assert [r[0] for r in a.table["rows"]] == [str(c) for c in cs]


@pytest.mark.parametrize("p", [1, 2, 3, 4, 6])
def test_the_order_of_a_method(p):
    for by in (2, 3, 10):
        errors = ", ".join(str(Q(7, by ** (p * k))) for k in range(3))
        assert run(f"orderof([{errors}], {by})").text == str(p)


def test_the_best_step_is_in_the_middle():
    """For a step that's too large, the formula is wrong, and for one that's too small, the digits cancel."""
    for n in (4, 6, 8, 10, 12):
        a = run(f"tinysteps(1/x, 3, {n})")
        k = round(-math.log10(float(D(plain(a.text)))))
        assert abs(k - n / 2) <= 1.5, n
        assert a.table["rows"][-1][1] == "0"


@pytest.mark.parametrize("line, kind", [
    ("sigfigs(5, 0)", MathLimitError), ("precisely(pi, 51)", MathLimitError), ("relerror(1, 0)", MathDomainError), ("binary(2^70)", MathLimitError), ("binary(1/3, 61)", MathLimitError), ("frombinary(12)", MathSyntaxError),
    ("frombinary(x)", MathSyntaxError), ("stored(10^400)", MathLimitError), ("stored(10^-400)", MathLimitError), ("spacing(0)", MathDomainError), ("fewdigits(3, 3)", MathSyntaxError), ("fewdigits(1/(1 - 0.9999), 3)", MathDomainError),
    ("fewdigits(sqrt(1 - 2), 3)", MathDomainError), ("addup(3, 2)", MathShapeError), ("addup([1], 2)", MathShapeError), ("condition(x - 1, 1)", MathDomainError), ("condition(x, a)", MathDomainError), ("horner(sin(x), 1)", MathDomainError),
    ("orderof([1, 0])", MathDomainError), ("orderof([1, 0.5], 1)", MathDomainError), ("orderof([1])", MathShapeError), ("tinysteps(x^2, a, 4)", MathDomainError), ("precisely(x, 5)", MathError)])
def test_what_cannot_be_worked_out_says_why(line, kind):
    with pytest.raises(kind) as found:
        run(line)
    assert found.value.message
