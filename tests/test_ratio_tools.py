"""The math tools for ratios and percentages, against plain Python, with random numbers from a fixed seed."""
import math
import random
import re
from fractions import Fraction as F

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError
from sparkquill.mathkit import run


def number(rng: random.Random) -> tuple[str, F]:
    n, kind = rng.randint(1, 200), rng.randrange(4)
    text = str(n) if kind < 2 else f"{n}.{rng.randint(1, 99)}" if kind == 2 else f"{n} 1/{rng.randint(2, 9)}"
    return text, sum(F(part) for part in text.split())


def worth(text: str) -> F:
    """What a tool says: 12, 2.5, 7/3, 15% or -(33 1/3)%."""
    plain = text.replace("(", "").replace(")", "")
    size = sum(F(part) for part in plain.strip("-%").split())
    return size * (-1 if plain.startswith("-") else 1) / (100 if plain.endswith("%") else 1)


@pytest.mark.parametrize("seed", range(80))
def test_ratios_and_shares(seed):
    rng = random.Random(seed)
    (a, x), (b, y), (c, z) = (number(rng) for _ in range(3))
    first, second = map(int, run(rng.choice([f"ratio({a}, {b})"] + [f"{a} : {b}"] * (" " not in a + b))).text.split(" : "))
    assert F(first, second) == x / y and math.gcd(first, second) == 1
    shares = [worth(part) for part in run(f"share({a}, {b}, {c})").text.strip("[]").split(",")]
    assert sum(shares) == x and shares[0] * z == shares[1] * y
    assert worth(run(f"ruleofthree({a}, {b}, {c})").text) == y / x * z and worth(run(f"tradeoff({a}, {b}, {c})").text) == x * y / z


@pytest.mark.parametrize("seed", range(80))
def test_the_three_questions_about_percent(seed):
    rng = random.Random(seed)
    (a, x), (b, y) = number(rng), number(rng)
    sign = rng.choice(["", "%"])
    assert worth(run(f"percent({a}, {b})").text) == x / y and worth(run(f"percent({a})").text) == x
    assert worth(run(f"percentof({a}{sign}, {b})").text) == x * y / 100 and worth(run(f"hundred({a}{sign}, {b})").text) == y / x * 100
    assert worth(run(f"percentchange({a}, {b})").text) == y / x - 1


@pytest.mark.parametrize("seed", range(60))
def test_changes_in_a_row(seed):
    rng = random.Random(seed)
    (a, x), changes = number(rng), [rng.randint(-95, 100) for _ in range(rng.randint(2, 5))]
    found = run(f"afterpercent({a}, {', '.join(map(str, changes))})")
    right = x * math.prod(1 + F(p, 100) for p in changes)
    assert worth(found.text) == right == worth(found.table["rows"][-1][2])
    if said := re.search(r"it's (.+)% (more|less)", found.note):
        assert worth(said[1]) * (1 if said[2] == "more" else -1) / 100 == right / x - 1
    years, p = rng.randint(1, 30), rng.randint(1, 15)
    money = run(f"interest({a}, {p}, {years})")
    assert abs(F(money.text) - x * (1 + F(p, 100)) ** years) <= F(1, 200) and len(money.table["rows"]) == years + 1


def test_a_line_as_people_say_it():
    assert run("15% of 80").text == run("percentof(15, 80)").text == "12" and run("3/4 of 60").text == "45" and run("33 1/3 % of 60").text == "20"
    assert run("200 - 15% of 200").text == "170" and run("15% of (30 + 50)").text == "12" and run("12:18").text == "2 : 3" and run("1 : 2.5 : 4").text == "2 : 5 : 8"


def test_what_the_tools_say():
    assert "both by 6: 2 : 3" in run("ratio(12, 18)").steps[0][0] and "2/5 of everything" in run("ratio(12, 18)").note and "as short as possible" in run("ratio(3, 7)").steps[0][0]
    assert run("percent(1, 3)").text == "33 1/3%" and "33.33%" in run("percent(1, 3)").note and worth(run("33 1/3%").text) == F(1, 3)
    assert run("percentchange(80, 60)").text == "-25%" and "a minus" in run("percentchange(80, 60)").steps[-1][0] and "Nothing has changed" in run("percentchange(5, 5)").steps[0][0]
    assert "4% less" in run("afterpercent(80, 20, -20)").note and "exactly as much" in run("afterpercent(80, 25, -20)").note
    assert run("interest(1000, 3, 5)").text == "1159.27" and "1150.00" in run("interest(1000, 3, 5)").note


@pytest.mark.parametrize(("line", "error"), [
    ("ratio(1, 0)", MathDomainError), ("5 : 0", MathDomainError), ("ratio(1, x)", MathSyntaxError), ("share(0, 1, 2)", MathDomainError), ("ruleofthree(0, 1, 2)", MathDomainError),
    ("percent(3, 0)", MathDomainError), ("percent(-1)", MathDomainError), ("percentof(-5, 80)", MathDomainError), ("percentchange(0, 5)", MathDomainError), ("afterpercent(80, -120)", MathDomainError),
    ("interest(100, 5, 1.5)", MathDomainError), ("interest(100, 101, 2)", MathLimitError), ("percent(1, " + "9" * 13 + ")", MathLimitError), ("ratio(sqrt(2), 1)", MathSyntaxError),
])
def test_what_cant_be_done(line, error):
    with pytest.raises(error):
        run(line)
