"""The math tools for decimals, against plain Python, with random numbers from a fixed seed."""
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction as F

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError
from sparkquill.mathkit import run


def text(line: str) -> str:
    return run(line).text


def decimal(rng: random.Random, most: int = 3) -> str:
    places = rng.randint(1, most)
    return f"{rng.randrange(10 ** rng.randint(0, 4))}.{rng.randrange(10 ** places):0{places}d}"


def repeating(top: int, low: int) -> tuple[str, str, str]:
    """Long division by hand: the whole number, the digits that come once, and the ones that repeat."""
    whole, left = divmod(top, low)
    digits, seen = "", {}
    while left and left not in seen:
        seen[left] = len(digits)
        digits, left = digits + str(left * 10 // low), left * 10 % low
    return (str(whole), digits[:seen[left]], digits[seen[left]:]) if left else (str(whole), digits, "")


@pytest.mark.parametrize("seed", range(80))
def test_two_decimals(seed):
    rng = random.Random(seed)
    a, b = decimal(rng), decimal(rng)
    x, y = F(a), F(b)
    assert F(text(f"column({a} + {b})")) == x + y and F(text(f"column({a}*{b})")) == x * y
    assert F(text(f"column({max(a, b, key=F)} - {min(a, b, key=F)})")) == abs(x - y)
    assert text(f"compare({a}, {b})").split()[1] == ("<" if x < y else ">" if x > y else "=")
    places = rng.randint(0, 2)
    unit = Decimal(1).scaleb(-places)
    assert text(f"nearest({a}, {unit})") == str(Decimal(a).quantize(unit, ROUND_HALF_UP))
    assert sum(F(part) for part in text(f"places({a})").split(" + ")) == x
    back = text(f"tofraction({a})")
    assert F(back) == x and back == str(x)


@pytest.mark.parametrize("seed", range(80))
def test_dividing_until_it_ends_or_repeats(seed):
    rng = random.Random(seed)
    top, low = rng.randint(1, 60), rng.randint(2, 45)
    whole, once, group = repeating(top, low)
    found = text(f"todecimal({top}/{low})")
    if group:
        assert found.endswith("…") and (whole + "." + once + group * 40).startswith(found[:-1]) and len(found) > len(whole) + len(once) + len(group)
        start = f"{whole}.{once}" if once else whole
        assert F(text(f"tofraction({start}, {group})")) == F(top, low)
    else:
        assert found == (f"{whole}.{once}" if once else whole)
    tenths = rng.randint(1, 60)
    assert F(text(f"column({F(top * tenths, 10).numerator / F(top * tenths, 10).denominator:.1f}/{tenths})")) == F(top, 10)


@pytest.mark.parametrize("seed", range(60))
def test_the_points_stand_below_each_other(seed):
    rng = random.Random(seed)
    a, b = decimal(rng), decimal(rng)
    table = run(f"column({a} + {b})").table
    worth = [F(place) for place in table["head"][1:]]
    rows = [sum(int(c or 0) * w for c, w in zip(cells, worth)) for name, *cells in table["rows"] if name != "carried"]
    assert rows[-1] == sum(rows[:-1]) == F(a) + F(b)


@pytest.mark.parametrize("seed", range(60))
def test_every_step_of_a_calculation_is_true(seed):
    rng = random.Random(seed)
    a, b, c = (decimal(rng, 2) for _ in range(3))
    line = rng.choice([f"{a} + {b}*{c}", f"({a} + {b})*{c}", f"{a}*{b} - {c}", f"{a} - ({b} - {c})", f"({a} + {b})/8"])
    found = run(line)
    right = eval(re.sub(r"\d+(\.\d+)?", r"F('\g<0>')", line), {"__builtins__": {}, "F": F})
    assert F(found.text) == right, line
    said = [re.search(r": (.+) = ([\d./-]+)\.$", words) for words, _ in found.steps]
    assert said and F(said[-1][2]) == right, (line, found.steps)
    for step in said:
        left = re.sub(r"\d+(\.\d+)?", r"F('\g<0>')", step[1].replace("·", "*").replace("÷", "/"))
        assert eval(left, {"__builtins__": {}, "F": F}) == F(step[2]), (line, step[0])


def test_what_the_tools_say():
    assert text("nearest(2.96, 0.1)") == "3.0" and text("nearest(3.499, 0.01)") == "3.50"
    assert text("words(24.375)") == "twenty-four point three seven five" and "thousandths" in run("words(24.375)").note
    assert "Zeros at the end" in run("compare(2.10, 2.1)").steps[0][0] and "0.80 and 0.45" in run("compare(0.8, 0.45)").steps[0][0]
    assert text("column(1.5 - 2.5)") == "-1" and "The digits 45 repeat" in run("todecimal(5/11)").note and "only 10006 different" in run("todecimal(1/10007)").note
    assert "Count the digits after the points: 1 and 2" in run("column(1.2*0.34)").steps[-1][0]
    assert [words for words, _ in run("0.1 + 0.2").steps] == ["Add: 0.1 + 0.2 = 0.3."]


@pytest.mark.parametrize(("line", "error"), [
    ("places(-1.5)", MathDomainError), ("tofraction(1/3)", MathSyntaxError), ("tofraction(0.1, x)", MathSyntaxError), ("todecimal(sqrt(2))", MathSyntaxError), ("column(0.5/0)", MathDomainError),
    ("todecimal(1/0)", MathDomainError), ("column(0.1234567890123456789 + 1.5)", MathLimitError), ("tofraction(0, " + "12" * 31 + ")", MathLimitError),
])
def test_what_cant_be_done(line, error):
    with pytest.raises(error):
        run(line)
