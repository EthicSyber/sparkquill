"""The math tools for whole numbers against trying one number after the other, with random numbers from a fixed seed."""
import itertools
import math
import random
import re

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathSyntaxError, SparkQuillError
from sparkquill.mathkit import run

from .test_whole_lessons import bar_sum, card_sum, common, is_prime, multiple, order, splits, strangers, written, zeros


def text(line: str) -> str:
    return run(line).text


def listed(line: str) -> list[int]:
    return [int(v) for v in re.findall(r"-?\d+", text(line))]


@pytest.mark.parametrize("seed", range(60))
def test_one_number_taken_apart(seed):
    n = random.Random(seed).randint(1, 900)
    assert listed(f"divisors({n})") == splits(n) and text(f"divisorcount({n})") == str(len(splits(n))) and text(f"divisorsum({n})") == str(sum(splits(n)))
    assert text(f"totient({n})") == str(strangers(n)) and text(f"isprime({n})") == str(is_prime(n)).lower() and text(f"primecount({n})") == str(sum(map(is_prime, range(n + 1))))
    assert ("perfect" in (run(f"divisorsum({n})").note or "")) == (sum(splits(n)) == 2 * n)
    if n > 1:
        parts = [p.split("^") for p in text(f"primefactors({n})").split("*")]
        assert math.prod(int(p) ** int(*k or [1]) for p, *k in parts) == n and all(is_prime(int(p)) for p, *_ in parts)
    for base in (2, 7, 16):
        assert text(f"base({n}, {base})") == written(n, base)


@pytest.mark.parametrize("seed", range(80))
def test_two_numbers(seed):
    rng = random.Random(seed)
    a, b, c = rng.randint(1, 90), rng.randint(1, 90), rng.randint(0, 200)
    g = common(a, b)
    assert text(f"gcd({a}, {b})") == str(g) and text(f"lcm({a}, {b})") == str(multiple(a, b)) and text(f"mod(-{a}, {b})") == str(-a % b)
    found, x, y = listed(f"bezout({a}, {b})")
    assert found == g == a * x + b * y
    said = text(f"dioph({a}, {b}, {c})")
    if c % g:
        assert said == "no solution"
    else:
        ways = [tuple(eval(part.replace("k", f"*({k})") if re.search(r"\dk", part) else part.replace("k", f"({k})")) for part in said.strip("[]").split(", ")) for k in range(-3, 4)]
        assert all(a * x + b * y == c for x, y in ways) and {abs(q[0] - p[0]) for p, q in itertools.pairwise(ways)} == {b // g}


@pytest.mark.parametrize("seed", range(80))
def test_clocks(seed):
    rng = random.Random(seed)
    n, a, b, e = rng.randint(2, 40), rng.randint(1, 60), rng.randint(0, 60), rng.randint(0, 300)
    assert text(f"powmod({a}, {e}, {n})") == str(a ** e % n)
    right = [x for x in range(n) if (a * x - b) % n == 0]
    said = text(f"congruence({a}, {b}, {n})")
    assert listed(f"congruence({a}, {b}, {n})") == right if right else said == "no solution"
    if common(a, n) == 1:
        assert a * int(text(f"modinv({a}, {n})")) % n == 1 and text(f"order({a}, {n})") == str(order(a, n))
    m, r, s = rng.randint(2, 20), rng.randint(0, 9), rng.randint(0, 9)
    both = [x for x in range(m * n) if (x - r) % m == 0 and (x - s) % n == 0]
    if both:
        assert text(f"crt([{r}, {s}], [{m}, {n}])") == str(both[0])


def test_tables_and_primes():
    for n in (2, 5, 8, 11):
        assert text(f"timestable({n})") == str([[a * b % n for b in range(1, n)] for a in range(1, n)])
    for n, p in ((100, 5), (30, 2), (50, 7), (4, 5)):
        assert math.factorial(n) % p ** int(text(f"factpower({n}, {p})")) == 0 < math.factorial(n) % p ** (int(text(f"factpower({n}, {p})")) + 1)
    assert text("factpower(140, 5)") == str(zeros(140))
    for n in (4, 28, 100, 998):
        pairs = {(p, n - p) for p in range(2, n // 2 + 1) if is_prime(p) and is_prime(n - p)}
        found = listed(f"goldbach({n})")
        assert {*zip(found[::2], found[1::2])} == pairs


@pytest.mark.parametrize("seed", range(20))
def test_check_digits(seed):
    rng = random.Random(seed)
    code = "".join(str(rng.randint(1, 9)) for _ in range(12))
    assert bar_sum(code + text(f"ean({code})")) % 10 == 0 and card_sum(code + text(f"luhn({code})")) % 10 == 0


@pytest.mark.parametrize("line", ["gcd(252, 198)", "lcm(12, 18)", "base(47, 16)", "bezout(252, 198)", "primefactors(360)", "powmod(3, 100, 7)", "modinv(3, 7)", "congruence(3, 5, 7)", "totient(36)",
                                  "divisorsum(28)", "divisorcount(360)", "factpower(100, 5)", "dioph(5, 8, 71)", "mod(-7, 5)"])
def test_each_step_with_numbers_is_true(line):
    formulas = [step["text"] for step in run(line).to_dict()["steps"] if "text" in step]
    checked = [eval("==".join(re.sub(r"(\d)\(", r"\1*(", f).replace("^", "**").replace(")(", ")*(").split("="))) for f in formulas if re.fullmatch(r"[\d+*/^() =-]+", f) and "=" in f]
    assert formulas and all(checked) and (checked or line.startswith(("dioph", "congruence"))), formulas


def test_what_does_not_work_is_explained():
    assert text("congruence(6, 5, 10)") == text("dioph(6, 9, 20)") == "no solution" and "3" in str(run("dioph(6, 9, 20)").steps)
    assert run("isprime(91)").steps[0][0] == "7 divides it." and text("primecount(-3)") == "0"


@pytest.mark.parametrize("line", ["modinv(2, 6)", "order(2, 10)", "crt([1, 2], [4, 6])", "goldbach(27)", "goldbach(1002)", "timestable(1)", "timestable(25)", "factpower(10, 4)", "luhn(-1)", "ean(1/2)",
                                  "dioph(0, 0, 1)", "congruence(1, 2, 0)", "divisorsum(0)", "base(5, 1)", "luhn(1, 2)"])
def test_errors_belong_to_the_family(line):
    with pytest.raises((MathDomainError, MathLimitError, MathSyntaxError)) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and caught.value.message
