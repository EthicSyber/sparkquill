"""The math tools for motion in small steps, against the methods of the lesson test and against known solutions."""
import math
import random
from fractions import Fraction as Q

import pytest

from sparkquill.errors import MathConvergenceError, MathDomainError, MathLimitError, MathShapeError, MathSyntaxError
from sparkquill.mathkit import run

from .test_stepping_lessons import back, hop, looks, lorenz, one, rod, speed_first, swing, walk

SEEDS = range(20)
#: What's typed, the rule, and the solution from (0, y).
RULES = [
    ("y' = x + y", lambda x, y: x + y, lambda x, y: (y + 1) * math.exp(x) - x - 1),
    ("y' = -2y", lambda _, y: -2 * y, lambda x, y: y * math.exp(-2 * x)),
    ("y' = y(1 - y)", lambda _, y: y * (1 - y), lambda x, y: y / (y + (1 - y) * math.exp(-x))),
    ("y' + 3y = x", lambda x, y: x - 3 * y, lambda x, y: (y + 1 / 9) * math.exp(-3 * x) + x / 3 - 1 / 9),
    ("y' = cos(x)*y", lambda x, y: math.cos(x) * y, lambda x, y: y * math.exp(math.sin(x))),
]
#: A push, its rule, and the energy of the place.
PUSHES = [("-x", lambda x: -x, lambda x: x * x / 2), ("-4sin(x)", lambda x: -4 * math.sin(x), lambda x: -4 * math.cos(x)), ("-x^3", lambda x: -x ** 3, lambda x: x ** 4 / 4), ("2 - x", lambda x: 2 - x, lambda x: x * x / 2 - 2 * x)]


def number(text: str) -> float:
    return float(text.replace("*10^", "e"))


def near(text: str, true: float, places: float = 1e-7) -> bool:
    return math.isclose(number(text), true, rel_tol=places, abs_tol=places)


def read(result) -> list:
    return [float(Q(v)) if "/" in v else number(v) for v in result.text.strip("()").split(", ")]


@pytest.mark.parametrize("seed", SEEDS)
def test_better_steps(seed):
    rng = random.Random(seed)
    text, f, true = RULES[seed % 5]
    y, end, n = rng.randint(1, 30) / 10, rng.randint(2, 20) / 10, rng.randint(1, 15)
    typed = f"{text}, y(0) = {y}, {end}, {n}"
    for tool, way in (("heun", "Heun"), ("midstep", "middle"), ("rungekutta", "RK4"), ("euler", "Euler")):
        result = run(f"{tool}({typed})")
        assert near(result.text, one(way, f, 0, y, end / n, n)), tool
        rows = result.table["rows"]
        assert len(rows) == n + 1
        if way != "Euler":
            assert all(near(a, s[0]) for a, s in zip(rows[0][2:], looks(way, lambda x, v: [f(x, v[0])], 0, [y], end / n), strict=True))
    value = y
    for k in range(n):
        x, h, low, high = (k + 1) * end / n, end / n, -50.0, 50.0
        if seed % 5 in (1, 3):
            value = back({1: 2, 3: 3}[seed % 5], {1: 0, 3: x / 3}[seed % 5], value, h)
        else:  # The step has to land where the equation holds.
            break
        assert low < value < high
    else:
        assert near(run(f"backward({typed})").text, value)
    looked = 4 * rng.randint(1, 10)
    result = run(f"steprace({text}, y(0) = {y}, {end}, {looked})")
    assert near(result.text, true(end, y), 1e-6)
    for (_, steps, said, gap), (way, each) in zip(result.table["rows"], (("Euler", 1), ("Heun", 2), ("middle", 2), ("RK4", 4)), strict=True):
        real = one(way, f, 0, y, end * each / looked, looked // each)
        assert int(steps) * each == looked and near(said, real) and math.isclose(number(gap), abs(real - true(end, y)), rel_tol=6e-3, abs_tol=2e-8)


@pytest.mark.parametrize("seed", SEEDS)
def test_a_backward_step_fits_its_end(seed):
    text, f, _ = RULES[seed % 5]
    y, h = 0.2 + seed / 10, 0.1 + 0.05 * (seed % 4)
    value = number(run(f"backward({text}, y(0) = {y}, {h}, 1)").text)
    assert math.isclose(value, y + h * f(h, value), abs_tol=1e-6)


@pytest.mark.parametrize("seed", SEEDS)
def test_steps_that_fit(seed):
    text, _, true = RULES[seed % 5]
    room = (0.01, 0.001)[seed % 2]
    result = run(f"stepfit({text}, y(0) = 0.5, 2, {room})")
    assert abs(number(result.text) - true(2, 0.5)) < 60 * room and all(number(r[3]) <= room for r in result.table["rows"])
    tighter = run(f"stepfit({text}, y(0) = 0.5, 2, {room / 25:.6f})")
    assert int(tighter.note.split()[0]) > 3 * int(result.note.split()[0]) and abs(number(tighter.text) - true(2, 0.5)) < room


@pytest.mark.parametrize("z", [-3, -2.7, -2, -1, -0.5, 0.3, 1, 2])
def test_the_factor_of_a_step(z):
    rows = {r[0]: r for r in run(f"onestep({z})").table["rows"]}
    for name, way in (("Euler", "Euler"), ("Heun", "Heun"), ("the middle", "middle"), ("Runge-Kutta", "RK4")):
        factor = one(way, lambda _, y: z * y, 0, 1, 1)
        assert near(rows[name][1], factor, 1e-5) and rows[name][2].split()[0] == ("stays" if math.isclose(abs(factor), 1) else "grows" if abs(factor) > 1 else "fades") and ("jumps" in rows[name][2]) == (factor < 0)
    assert near(rows["the truth"][1], math.exp(z), 1e-5) and (rows["backward"][1] == "" if z == 1 else near(rows["backward"][1], 1 / (1 - z), 1e-5))


@pytest.mark.parametrize("seed", SEEDS)
def test_several_letters(seed):
    rng = random.Random(seed)
    a, b, end, n = rng.randint(-20, 20) / 10, rng.randint(-20, 20) / 10, rng.randint(1, 5), rng.randint(5, 60)
    result = run(f"simulate([v, -x - 0.2v + t], (x, {a}), (v, {b}), {end}, {n})")
    way = walk("RK4", lambda t, s: [s[1], -s[0] - 0.2 * s[1] + t], 0, [a, b], end / n, n)
    assert all(math.isclose(p, q, rel_tol=1e-5, abs_tol=1e-6) for p, q in zip(read(result), way[-1], strict=True))
    push = rng.choice((0.1, 0.001))
    moved = walk("RK4", lambda t, s: [s[1], -s[0] - 0.2 * s[1] + t], 0, [a + push, b], end / n, n)
    assert math.isclose(number(run(f"tinypush([v, -x - 0.2v + t], (x, {a}), (v, {b}), {push}, {end}, {n})").text), math.dist(way[-1], moved[-1]), rel_tol=0.06)


def test_chaos():
    a, b = (walk("RK4", lorenz, 0, [x, 1, 1], 0.01, 1500)[-1] for x in (1, 1.001))
    result = run("tinypush([10(y - x), x*(28 - z) - y, x*y - 8/3*z], (x, 1), (y, 1), (z, 1), 0.001, 15, 1500)")
    assert math.isclose(number(result.text), math.dist(a, b), rel_tol=0.06) and "times as large" in result.note
    assert run("tinypush([-x], (x, 1), 0.1, 3, 30)").note == "The gap got smaller." and run("tinypush([v, -x], (x, 1), (v, 0), 0.1, 3, 30)").note == "The gap didn't grow."


@pytest.mark.parametrize("seed", SEEDS)
def test_place_and_speed(seed):
    rng = random.Random(seed)
    text, push, high = PUSHES[seed % 4]
    x, v, end, n = rng.randint(-15, 15) / 10, rng.randint(-15, 15) / 10, rng.randint(1, 8), rng.randint(20, 80)
    h, first = end / n, v * v / 2 + high(x)
    p, u = x, v
    for _ in range(n):
        p, u = hop(push, p, u, h)
    result = run(f"leapfrog({text}, (x, {x}, {v}), {end}, {n})")
    assert math.isclose(number(result.text), p, rel_tol=1e-5, abs_tol=1e-6)
    rows = {r[0]: r for r in run(f"energyrace({text}, (x, {x}, {v}), {end}, {n})").table["rows"]}
    for name, way in (("Euler", "Euler"), ("Runge-Kutta", "RK4"), ("speed first", speed_first), ("leapfrog", hop)):
        p, u = x, v
        for _ in range(n):
            p, u = walk(way, lambda _, s: [s[1], push(s[0])], 0, [p, u], h, 1)[1] if isinstance(way, str) else way(push, p, u, h)
            if max(abs(p), abs(u)) > 1e6:
                break
        if max(abs(p), abs(u)) > 1e6:
            assert rows[name][1] == "runs away"
            continue
        assert math.isclose(number(rows[name][1]), p, rel_tol=1e-5, abs_tol=1e-6) and math.isclose(number(rows[name][3]), u * u / 2 + high(p) - first, rel_tol=6e-3, abs_tol=2e-8), name


@pytest.mark.parametrize("speed", [0.8, 1, 1.2, 1.3])
def test_planets(speed):
    size = 1 / (2 - speed ** 2)
    turn = 2 * math.pi * size ** 1.5
    result = run(f"orbit([1, 0], [0, {speed}], 1, {turn}, 4000)")
    assert math.dist(read(result), (1, 0)) < 0.005 and math.dist([number(v) for v in result.table["rows"][5][1:3]], (1 - 2 * size, 0)) < 0.002
    says = result.steps[1][0]
    assert f"one turn takes {turn:.5g}".rstrip("0") in says and f"{min(1, 2 * size - 1):.5g} to {max(1, 2 * size - 1):.5g}" in says
    assert "never comes back" in run("orbit([1, 0], [0, 1.5], 1, 5, 100)").steps[1][0]


@pytest.mark.parametrize("degrees", [1, 10, 45, 90, 135, 170, 179])
def test_the_pendulum(degrees):
    assert math.isclose(number(run(f"pendulum({degrees} deg, 1)").text), swing(degrees), rel_tol=1e-5) and math.isclose(number(run(f"pendulum({degrees} deg, 4)").text), 2 * swing(degrees), rel_tol=1e-5)


@pytest.mark.parametrize("b, g, ill", [(0.4, 0.1, 0.001), (0.5, 0.25, 0.01), (1.5, 0.3, 0.0001), (0.05, 0.1, 0.1)])
def test_epidemics(b, g, ill):
    result = run(f"epidemic({b}, {g}, {ill}, 300)")
    for day, *shares in result.table["rows"]:
        assert day and math.isclose(sum(map(number, shares)), 1, abs_tol=2e-4)
    # From s' and c' follows that c + s - g/b*ln(s) stays the same.
    peak = 1 - g / b * (1 + math.log(b * (1 - ill) / g)) if b * (1 - ill) > g else ill
    assert math.isclose(number(result.text), peak, abs_tol=2e-3)
    left = number(result.table["rows"][-1][1])
    assert math.isclose(left - g / b * math.log(left), 1 - g / b * math.log(1 - ill), abs_tol=2e-3)


@pytest.mark.parametrize("seed", SEEDS)
def test_heat(seed):
    rng = random.Random(seed)
    temps, share, n = [Q(rng.randint(-20, 100)) for _ in range(rng.randint(3, 9))], Q(rng.randint(1, 5), 5), rng.randint(1, 12)
    result = run(f"heatrod([{', '.join(map(str, temps))}], {share}, {n})")
    assert all(math.isclose(a, b, rel_tol=1e-5, abs_tol=1e-5) for a, b in zip(read(result), map(float, rod(temps, share, n)), strict=True))
    assert ("at most 1/2" in result.steps[1][0]) == (share <= Q(1, 2))


@pytest.mark.parametrize("line, kind", [
    ("heun(y' = x + y, y(0) = 1, 1, 0)", MathLimitError), ("heun(y' = x + z, y(0) = 1, 1, 4)", MathSyntaxError), ("rungekutta(y' = y^2, y(0) = 1, 3, 40)", MathConvergenceError), ("steprace(y' = y, y(0) = 1, 1, 6)", MathLimitError), ("steprace(y' = y^2, y(0) = 1, 2, 8)", MathConvergenceError),
    ("stepfit(y' = y, y(0) = 1, 1, 0)", MathDomainError), ("stepfit(y' = y, y(0) = 1, -1, 0.1)", MathDomainError), ("onestep(x)", MathDomainError), ("onestep(200)", MathLimitError), ("simulate([v], (x, 1), (v, 0), 1, 10)", MathShapeError),
    ("simulate([t], (t, 1), 1, 10)", MathSyntaxError), ("simulate([v, -y], (x, 1), (v, 0), 1, 10)", MathSyntaxError), ("simulate([c, -i], (c, 1), (i, 0), 1, 10)", MathSyntaxError), ("simulate([x], (x, 1), 0, 10)", MathDomainError), ("simulate([x^2], (x, 1), 5, 50)", MathConvergenceError),
    ("simulate([x], (x, 1), 1, 20000)", MathLimitError), ("tinypush([x], (x, 1), 0, 1, 10)", MathDomainError), ("leapfrog(-v, (x, 1, 0), 1, 10)", MathSyntaxError), ("leapfrog(-x, (x, 1), 1, 10)", MathSyntaxError), ("orbit([1, 0, 0], [0, 1], 1, 1, 10)", MathShapeError),
    ("orbit([0, 0], [0, 1], 1, 1, 10)", MathDomainError), ("pendulum(pi, 1)", MathDomainError), ("pendulum(1, 0)", MathDomainError), ("epidemic(0.4, 0, 0.1, 10)", MathDomainError), ("epidemic(0.4, 0.1, 0.1, 2000)", MathLimitError), ("heatrod([1, 2], 1/4, 1)", MathShapeError),
    ("heatrod([1, 2, 3], 2, 1)", MathDomainError), ("heatrod([1, 2, 3], 1/4, 500)", MathLimitError)])
def test_what_cannot_be_worked_out_says_why(line, kind):
    with pytest.raises(kind) as found:
        run(line)
    assert found.value.message
