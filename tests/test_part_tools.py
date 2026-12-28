"""The math tools for fractions, against plain Python, with random numbers from a fixed seed."""
import math
import random
import re
from fractions import Fraction as F

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError
from sparkquill.mathkit import run


def text(line: str) -> str:
    return run(line).text


def worked_out(code: str) -> F:
    """A line with fractions and mixed numbers, worked out by Python."""
    code = re.sub(r"(\d+) (\d+)/(\d+)", r"(\1+\2/\3)", code)
    code = re.sub(r"(?<=[\d)])\s*\(", "*(", code.replace("^", "**"))
    return eval(re.sub(r"\d+", r"F('\g<0>')", code), {"__builtins__": {}, "F": F})


def fraction(rng: random.Random) -> str:
    low = rng.randint(2, 12)
    return rng.choice([f"{rng.randint(0, 20)}/{low}", f"{rng.randint(1, 5)} {rng.randint(1, low - 1)}/{low}", str(rng.randint(1, 12))])


def calculation(rng: random.Random, depth: int) -> str:
    if depth == 0:
        return fraction(rng)
    one, two = calculation(rng, depth - 1), calculation(rng, rng.randrange(depth))
    return rng.choice([f"{one} + {two}", f"{one} - ({two})", f"({one})*({two})", f"({one})/({two})", f"({one})^2", f"-({one})"])


@pytest.mark.parametrize("seed", range(100))
def test_every_step_is_true(seed):
    line = calculation(random.Random(seed), 1 + seed % 3)
    try:
        right = worked_out(line)
    except ZeroDivisionError:
        with pytest.raises(MathDomainError):
            run(line)
        return
    found = run(line)
    assert F(found.text) == right, line
    steps = [s["text"] for s in found.to_dict().get("steps", []) if "text" in s]
    for step in steps:
        assert len({worked_out(side) for side in step.split(" = ")}) == 1, (line, step)
    if steps:
        assert F(steps[-1].split(" = ")[-1]) == right, (line, steps)
    if "mixed number" in (found.note or ""):
        assert abs(worked_out(re.search(r"that's -?(.+)\.", found.note)[1])) == abs(right), line


@pytest.mark.parametrize("seed", range(60))
def test_two_fractions(seed):
    rng = random.Random(seed)
    a, b = F(rng.randint(1, 40), rng.randint(1, 20)), F(rng.randint(1, 40), rng.randint(1, 20))
    assert text(f"compare({a}, {b})") == f"{a} {'<' if a < b else '>' if a > b else '='} {b}"
    assert F(text(f"partof({a}, {b})")) == a * b and F(text(f"wholefrom({a}, {a * b})")) == b
    low = math.lcm(a.denominator, b.denominator)
    assert text(f"samebottom({a}, {b})") == "[" + ", ".join(f"{int(v * low)}/{low}" if low > 1 else str(v) for v in (a, b)) + "]"
    assert worked_out(text(f"mixed({a})")) == a
    whole = re.fullmatch(r"(\d+) (\d+)/(\d+)", text(f"mixed({a})"))
    assert bool(whole) == (a > 1 and a.denominator > 1) and (not whole or int(whole[2]) < int(whole[3]))
    k = rng.randint(1, 30)
    assert text(f"shorten({a.numerator * k}/{a.denominator * k})") == str(a)
    steps = run(f"shorten({a.numerator * k}/{a.denominator * k})").steps
    primes = [int(re.search(r"divided by (\d+)", words)[1]) for words, *_ in steps if "Both" in words]
    assert math.prod(primes) == k and all(all(p % d for d in range(2, p)) for p in primes)


def test_what_a_step_says():
    says = [step[0] for step in run("1 3/4 + 5/6").steps]
    assert says == ["Write 1 3/4 as a fraction: 1 * 4 + 3 = 7 parts of 1/4.", "Write both with the bottom 12.", "Add the tops. The bottom stays."]
    assert run("1 3/4 + 5/6").note == "As a mixed number, that's 2 7/12."
    assert run("(5/7)/(2/3)").steps[0][0] == "Dividing by 2/3 is the same as multiplying by 3/2."
    assert "The tops are the same" in run("compare(3/5, 3/7)").steps[0][0] and "can't get shorter" in run("shorten(3/7)").steps[0][0]
    assert run("shorten(84/126)").note.startswith("You can do it in one go: 42 ")


@pytest.mark.parametrize(("line", "error"), [
    ("shorten(x)", MathSyntaxError), ("mixed(sqrt(2))", MathSyntaxError), ("partof(-1/2, 3)", MathDomainError), ("wholefrom(0, 3)", MathDomainError), ("bysteps(1/2)", MathSyntaxError),
    ("1/0 + 1/2", MathDomainError), ("samebottom(1/7, 1/11, 1/13, 1/17, 1/19, 1/10^9, 1/3^9)", MathLimitError), ("mixed(10^16/3)", MathLimitError),
])
def test_what_cant_be_done(line, error):
    with pytest.raises(error):
        run(line)
