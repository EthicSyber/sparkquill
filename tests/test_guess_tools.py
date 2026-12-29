"""The math tools that solve step by step, against the same methods with plain fractions, and with equations whose solutions are known."""
import math
import random
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathConvergenceError, MathDomainError, MathLimitError, MathShapeError, MathSyntaxError
from sparkquill.mathkit import run

from .test_guess_lessons import chain, chord, cuts, jump, order, out_of, rounds, solve2, strong

SEEDS = range(25)


def number(text: str) -> float:
    return float(text.replace("*10^(", "e").replace("*10^", "e").replace(")", "").replace("(", "")) if text != "" else math.nan


def column(line: str, name: str) -> list:
    table = run(line).table
    return [number(r[table["head"].index(name)]) for r in table["rows"]]


def close(a, b, room: float = 1e-9) -> bool:
    return math.isclose(float(a), float(b), rel_tol=room, abs_tol=room)


def cubic(rng: random.Random):
    """A cubic with one change of sign between a and b, as text, as a function, and with its zero."""
    zero, tilt, a = Q(rng.randint(-40, 40), 7), rng.randint(1, 5), rng.randint(1, 3)
    f = lambda x: a * (x - zero) ** 3 + tilt * (x - zero)  # noqa: E731
    return f"{a}*(x - {zero})^3 + {tilt}*(x - {zero})".replace("- -", "+ "), f, zero


@pytest.mark.parametrize("seed", SEEDS)
def test_every_way_finds_the_zero(seed):
    rng = random.Random(seed)
    text, f, zero = cubic(rng)
    low, high = math.floor(zero) - rng.randint(0, 2), math.ceil(zero) + rng.randint(0, 2) + (zero.denominator == 1)
    for line in (f"safenewton({text}, {low}, {high}, 60)", f"secant({text}, {float(zero) + 0.4:.4f}, {float(zero) - 0.3:.4f}, 60)"):
        a = run(line)
        assert "settled" in a.note and close(number(a.text), zero), line
    a = column(f"falseposition({text}, {low}, {high}, 5)", "Next")
    lo, hi = Q(low), Q(high)
    for said in a:
        c = chord(f, lo, hi)
        assert close(said, c)
        lo, hi = (lo, c) if f(lo) * f(c) < 0 else (c, hi)


def test_the_leash_holds():
    """Newton alone runs away from these starts, but not between two ends."""
    for text, low, high, true in (("atan(x)", -30, 77, 0), ("x^3 - 2x + 2", -90, 1, -1.7692923542386314), ("ln(x)", "0.001", 90, 1), ("x^21 - 2", 0, 40, 2 ** (1 / 21)), ("x^3", -1, 3, 0)):
        a = run(f"safenewton({text}, {low}, {high}, 60)")
        assert close(number(a.text), true, 1e-8 if text != "x^3" else 1e-3), text
        ways = {r[3] for r in a.table["rows"]}
        assert ways <= {"tangent", "cut in half", "done"}
    assert "cut in half" in {r[3] for r in run("safenewton(atan(x), -30, 77)").table["rows"]}


@pytest.mark.parametrize("seed", SEEDS)
def test_cuts_and_signs(seed):
    rng = random.Random(seed)
    length, room = rng.randint(1, 50), Q(1, rng.randint(2, 10 ** 6))
    assert int(run(f"cuts(0, {length}, {room})").text) == cuts(length, room)
    zeros = rng.sample(range(-9, 9), 3)
    text = "*".join(f"(x - {z}.5)" for z in zeros).replace("- -", "+ ") if min(zeros) >= 0 else "*".join(f"(x - ({z} + 1/2))" for z in zeros)
    a = run(f"signchanges({text}, -10, 10, 20)")
    assert a.text == "3" and all(f"between {z} and {z + 1}" in a.note for z in zeros)


def test_a_pole_with_no_value_is_no_zero():
    assert run("signchanges(1/x, -1, 1, 2)").text == "0" and run("signchanges(1/x, -1, 2, 1)").text == "1"
    assert "at 2" in run("signchanges(x^2 - 4, 0, 4, 4)").note


@pytest.mark.parametrize("text, g", [("cos(x)", math.cos), ("1 + 1/x", lambda x: 1 + 1 / x), ("sqrt(x + 2)", lambda x: math.sqrt(x + 2)), ("e^(-x)", lambda x: math.exp(-x)), ("2.8*x*(1 - x)", lambda x: 2.8 * x * (1 - x))])
def test_round_and_round(text, g):
    said = column(f"fixedpoint(x = {text}, 0.6, 12)", "Comes out")
    assert all(close(a, b, 1e-8) for a, b in zip(said, chain(g, 0.6, 12)[1:], strict=True))
    p = chain(g, 0.6, 400)[-1]
    assert run(f"settles({text}, {p:.12f})").text == "yes"


@pytest.mark.parametrize("seed", SEEDS)
def test_the_jump_is_exact_for_a_geometric_series(seed):
    rng = random.Random(seed)
    goal, gap, q = Q(rng.randint(-20, 20)), Q(rng.randint(1, 9)), Q(rng.choice([-9, -5, -2, 1, 3, 7]), 10)
    vs = [goal + gap * q ** k for k in range(4)]
    assert close(jump(*vs[:3]), goal) and close(number(run(f"speedup([{', '.join(map(str, vs))}])").text), goal)


@pytest.mark.parametrize("p", [1, 2, 3])
def test_the_pace(p):
    errors = [Q(1, 10), Q(1, 100)]
    for _ in range(2):
        errors.append(errors[-1] * (errors[-1] / errors[-2]) ** p)
    a = run(f"pace([{', '.join(str(3 + e) for e in errors)}], 3)")
    assert close(number(a.text), p, 1e-3) and close(order(*map(float, errors[-3:])), p, 1e-9)


@pytest.mark.parametrize("seed", SEEDS)
def test_take_out_a_zero(seed):
    rng = random.Random(seed)
    cs, r = [rng.randint(1, 5), *(rng.randint(-9, 9) for _ in range(rng.randint(1, 5)))], rng.randint(-4, 4)
    n = len(cs) - 1
    a = run(f"deflate({' + '.join(f'({c})*x^{n - k}' for k, c in enumerate(cs))}, {r})")
    sums = out_of(cs, r)
    assert [int(row[2]) for row in a.table["rows"]] == sums and ("The last sum is 0" in a.note) == (sums[-1] == 0)
    left = " + ".join(f"({c})*x^{n - 1 - k}" for k, c in enumerate(sums[:-1]))
    assert run(f"{a.text} - ({left})").text == "0"


@pytest.mark.parametrize("seed", SEEDS)
def test_large_systems_round_by_round(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 5)
    m = [[rng.randint(-3, 3) for _ in range(n)] for _ in range(n)]
    for i in range(n):
        m[i][i] = rng.choice((1, -1)) * rng.randint(3, 14)
    b = [rng.randint(-20, 20) for _ in range(n)]
    assert run(f"dominant({m})").text == strong(m).lower()
    for name, at_once in (("jacobi", True), ("seidel", False)):
        true = rounds(m, b, 6, at_once)
        rows = run(f"{name}({m}, {b}, 6)").table["rows"][1:]
        assert all(close(number(t), v, 1e-8) for row, vs in zip(rows, true) for t, v in zip(row[1:], vs, strict=True)), name


@pytest.mark.parametrize("seed", SEEDS)
def test_newton_for_a_linear_system_needs_one_step(seed):
    rng = random.Random(seed)
    a, b, c, d = rng.choice([v for v in ((3, 1, 1, 2), (1, -2, 4, 1), (5, 3, -2, 1), (2, 7, 1, 1))])
    p, q = rng.randint(-9, 9), rng.randint(-9, 9)
    x, y = solve2(Q(a), b, c, d, p, q)
    found = run(f"newtonsystem(({a}x + ({b})*y = {p}, {c}x + ({d})*y = {q}), (1, 1))")
    assert len(found.table["rows"]) <= 3 and all(close(s, t, 1e-9) for s, t in zip(map(number, found.table["rows"][-1][1:3]), (x, y), strict=True))


def test_newton_for_three_letters():
    row = run("newtonsystem((x + y + z = 6, x*y + z = 5, x*y*z = 6), (0.8, 2.3, 3.2), 20)")
    x, y, z = map(number, row.table["rows"][-1][1:4])
    assert close(x + y + z, 6, 1e-8) and close(x * y + z, 5, 1e-8) and close(x * y * z, 6, 1e-8)


@pytest.mark.parametrize("line, kind", [
    ("falseposition(x^2 = 2, 3, 4)", MathDomainError), ("falseposition(x^2 = 2, 2, 1)", MathDomainError), ("safenewton(x*y, 0, 1)", MathDomainError), ("secant(x^2, 1, 1)", MathDomainError), ("secant(x^2 + 1, 1, -1)", MathConvergenceError),
    ("secant(ln(x), 3, 4)", MathConvergenceError), ("secant(x, a, 1)", MathDomainError), ("fixedpoint(x = x^2, 2)", MathConvergenceError), ("fixedpoint(2x = 3, 1)", MathSyntaxError), ("fixedpoint(cos(x), 1, 61)", MathLimitError),
    ("signchanges(x, 0, 1, 101)", MathLimitError), ("cuts(1, 1, 1)", MathDomainError), ("cuts(0, 1, 2^-1001)", MathLimitError), ("speedup([1, 2, 3])", MathDomainError), ("speedup([1, 2])", MathShapeError), ("pace([1, 1, 1], 0)", MathDomainError),
    ("deflate(sin(x), 1)", MathDomainError), ("deflate(x^2, a)", MathDomainError), ("newtonsystem(x^2, (1, 1))", MathShapeError), ("newtonsystem((x + y, x + y - 1), (1, 1))", MathConvergenceError), ("newtonsystem((x, y), (1, 1, 1))", MathShapeError),
    ("jacobi([[0, 1], [1, 0]], [1, 2])", MathDomainError), ("jacobi([[1, 99], [99, 1]], [1, 2], 30)", MathConvergenceError), ("seidel([[1, 2, 3]], [1])", MathShapeError), ("dominant([[a, 1], [1, 2]])", MathDomainError)])
def test_what_cannot_be_worked_out_says_why(line, kind):
    with pytest.raises(kind) as found:
        run(line)
    assert found.value.message
