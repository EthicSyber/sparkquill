"""The math tools that calculate by hand, against plain Python, with random numbers from a fixed seed."""
import random
import re
from fractions import Fraction

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError
from sparkquill.mathkit import run

SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
GROUPS = ["thousand", "million", "billion", "trillion"]


def text(line: str) -> str:
    return run(line).text


def said(words: str) -> int:
    """The number that a few words stand for."""
    whole = now = 0
    for word in words.replace("-", " ").split():
        if word in GROUPS:
            whole, now = whole + now * 1000 ** (GROUPS.index(word) + 1), 0
        else:
            now = now * 100 if word == "hundred" else now + (SMALL.index(word) if word in SMALL else 20 + 10 * TENS.index(word))
    return whole + now


def worked_out(code: str) -> Fraction:
    code = re.sub(r"(?<=[\d)])\s*\(", " * (", code.replace("·", "*").replace("÷", "/").replace("^", "**"))
    return eval(re.sub(r"\d+", r"Fraction('\g<0>')", code), {"__builtins__": {}, "Fraction": Fraction})


@pytest.mark.parametrize("seed", range(60))
def test_two_numbers(seed):
    rng = random.Random(seed)
    a, b = rng.randrange(10 ** rng.randint(1, 7)), rng.randrange(10 ** rng.randint(1, 5))
    assert said(text(f"words({a})")) == a == worked_out(text(f"places({a})"))
    assert text(f"compare({a}, {b})") == f"{a} {'<' if a < b else '>' if a > b else '='} {b}"
    assert text(f"column({a} + {b})") == str(a + b) and text(f"column({a} - {b})") == str(a - b)
    assert text(f"column({a} * {b})") == text(f"boxes({a}, {b})") == str(a * b)
    if b:
        q, r = divmod(a, b)
        assert text(f"longdiv({a}, {b})") == text(f"column({a} / {b})") == (f"{q} rest {r}" if r else str(q))
        assert text(f"nearest({a}, {b})") == str((2 * a + b) // (2 * b) * b)


def rows(line: str) -> dict[str, list[int]]:
    """The rows of a calculation in columns as numbers. A place can hold more than 9."""
    found: dict[str, list[int]] = {}
    for name, *cells in run(line).table["rows"]:
        found.setdefault(name, []).append(sum(int(c) * 10 ** i for i, c in enumerate(reversed(cells)) if c))
    return found


@pytest.mark.parametrize("seed", range(40))
def test_the_columns_add_up(seed):
    rng = random.Random(seed)
    a, b, c = (rng.randint(1, 10 ** rng.randint(1, 5)) for _ in range(3))
    a, b = max(a, b), min(a, b)
    table = rows(f"column({a} + {b} + {c})")
    assert table[""] == [a] and table["+"] == [b, c] and table["="] == [a + b + c]
    table = rows(f"column({a} - {b})")
    assert table[""] == [a] == table.get("regrouped", [a]) and table["-"] == [b] and table["="] == [a - b]
    table = rows(f"column({a} * {b})")
    lines = [table[""][1], *table["+"]] if "+" in table else []
    assert table["="] == [a * b] and (not lines or sum(lines) == a * b)
    for have, times, away, left in run(f"longdiv({a}, {b})").table["rows"]:
        assert int(times) * b == int(away) and int(have) - int(away) == int(left) < b


def calculation(rng: random.Random, depth: int) -> str:
    if depth == 0:
        return str(rng.randint(0, 12))
    one, two = calculation(rng, depth - 1), calculation(rng, rng.randrange(depth))
    return rng.choice([f"{one} + {two}", f"{one} - {two}", f"({one})*({two})", f"({one})^{rng.randint(1, 3)}", f"({one}*6)/{rng.choice((1, 2, 3, 6))}", f"{two} - ({one})"])


@pytest.mark.parametrize("seed", range(80))
def test_every_step_keeps_the_value(seed):
    line = calculation(random.Random(seed), 3)
    right, found = worked_out(line), run(line)
    assert Fraction(found.text) == right, line
    steps = found.to_dict().get("steps", [])
    if not all(re.search(r": .+ = .+\.$", step["say"]) for step in steps):  # a fraction came up on the way, see test_part_tools
        assert all(len({worked_out(side) for side in step["text"].split(" = ")}) == 1 for step in steps if "text" in step), (line, steps)
        return
    for step in steps:
        left, result = step["say"].split(": ")[1].rstrip(".").split(" = ")
        assert worked_out(left) == worked_out(result), (line, step)
        assert all(worked_out(side) == right for side in step["text"].split(" = ")), (line, step)


def test_the_order_of_the_steps():
    said = [words for words, _ in run("20 - 2*(1 + 3)^2/4").steps]
    assert said == ["In the brackets, add: 1 + 3 = 4.", "Above the bar, take the power: 4^2 = 16.", "Above the bar, multiply: 2 · 16 = 32.", "Divide: 32 ÷ 4 = 8.", "Subtract: 20 - 8 = 12."]
    assert [words.split(",")[0] for words, _ in run("(8 + 4)/(5 - 2)").steps][:2] == ["Above the bar", "Below the bar"]
    assert run("7 + 8").steps == [] and run("0.5 + 3*4").steps == []


def test_what_a_step_says():
    steps = [words for words, _ in run("column(5000 - 1768)").steps]
    assert steps[0].startswith("Ones: 0 is less than 8, so take 1 ten") and steps[1].startswith("Tens: 0 has nothing to give, so take 1 hundred")
    assert run("column(5000 - 1768)").note == "Check: 3232 + 1768 = 5000."
    assert "exactly in the middle" in run("nearest(3450, 100)").steps[1][0] and "decides" in run("compare(4507, 4570)").steps[1][0]
    assert "holds the place" in " ".join(words for words, _ in run("places(40507)").steps)


@pytest.mark.parametrize(("line", "error"), [
    ("longdiv(5, 0)", MathDomainError), ("words(-3)", MathDomainError), ("nearest(5, 0)", MathDomainError), ("places(10^15)", MathLimitError),
    ("column(10^9 * 10^9)", MathSyntaxError), ("column(1000000000 * 1000000000)", MathLimitError), ("column(x + 1)", MathSyntaxError), ("column(5 - 3 - 1)", MathSyntaxError),
    ("column(1/2 + 3)", MathSyntaxError), ("bysteps(3)", MathSyntaxError), ("column(" + " + ".join("1" * 13) + ")", MathLimitError), ("1/0 + 3*2", MathDomainError),
])
def test_what_cant_be_done(line, error):
    with pytest.raises(error):
        run(line)
