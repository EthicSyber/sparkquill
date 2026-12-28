"""The math tools for encryption against trying one number after the other, with random numbers from a fixed seed."""
import math
import random
import re

import pytest

from sparkquill.errors import MathDomainError, MathLimitError, MathShapeError, SparkQuillError
from sparkquill.mathkit import run

from .test_lock_lessons import LETTERS, add, passes, squares, times
from .test_whole_lessons import common, first, is_prime, order

PRIMES = [p for p in range(5, 60) if is_prime(p)]


def text(line: str) -> str:
    return run(line).text


def written(point) -> str:
    return "O" if point is None else str(list(point))


@pytest.mark.parametrize("seed", range(40))
def test_secret_writing(seed):
    rng = random.Random(seed)
    a, b = rng.randint(0, 999), rng.randint(0, 999)
    assert text(f"xor({a}, {b})") == str(sum(2 ** k for k in range(10) if (a // 2 ** k + b // 2 ** k) % 2))
    a, b = rng.choice([k for k in range(1, 26) if common(k, 26) == 1]), rng.randint(0, 40)
    table = dict(run(f"affine({a}, {b})").table["rows"])
    assert table == {c: LETTERS[(a * x + b) % 26] for x, c in enumerate(LETTERS)}
    back = re.fullmatch(r"(\d*)x(?: \+ (\d+))?", text(f"affine({a}, {b})"))
    assert all((int(back[1] or 1) * (a * x + b) + int(back[2] or 0)) % 26 == x for x in range(26))


@pytest.mark.parametrize("seed", range(60))
def test_primes_and_powers(seed):
    rng = random.Random(seed)
    n = 2 * rng.randint(3, 300) + 1
    a = rng.randint(2, n - 2)
    assert text(f"millerrabin({n}, {a})") == ("probably prime" if passes(n, a) else "composite")
    assert text(f"fermattest({n}, {a})") == ("probably prime" if pow(a, n - 1, n) == 1 else "composite")
    p, g, x, y = rng.choice(PRIMES), rng.randint(1, 60), rng.randint(1, 50), rng.randint(1, 50)
    if g % p:
        h = rng.randint(1, p - 1)
        assert text(f"dlog({g}, {h}, {p})") == str(next((k for k in range(p) if g ** k % p == h), "no solution"))
    assert text(f"diffie({g}, {p}, {x}, {y})") == str(g ** (x * y) % p)


@pytest.mark.parametrize("seed", range(40))
def test_keys_open_every_message(seed):
    rng = random.Random(seed)
    p, q = rng.sample(PRIMES[:8], 2)
    e = first(lambda k: common(k, (p - 1) * (q - 1)) == 1, rng.randint(2, 20))
    n, d = map(int, re.findall(r"\d+", text(f"rsa({p}, {q}, {e})")))
    assert n == p * q and all(pow(pow(m, e, n), d, n) == m for m in range(n))


@pytest.mark.parametrize("seed", range(40))
def test_squares_and_splitting(seed):
    rng = random.Random(seed)
    p, a, n = rng.choice(PRIMES), rng.randint(1, 80), rng.randint(2, 150)
    assert text(f"legendre({a}, {p})") == str(0 if a % p == 0 else 1 if a % p in squares(p) else -1)
    found = [x for x in range(n) if (x * x - a) % n == 0]
    assert text(f"sqrtmod({a}, {n})") == ("{" + ", ".join(map(str, found)) + "}" if found else "no solution")
    assert text(f"squarerests({n})") == "{" + ", ".join(map(str, squares(n))) + "}"
    odd = 2 * rng.randint(4, 900) + 1
    small = max(d for d in range(1, odd) if odd % d == 0 and d * d <= odd)
    assert text(f"fermatsplit({odd})") == str([small, odd // small])
    if not is_prime(odd):
        try:
            assert 1 < int(text(f"rho({odd})")) < odd and odd % int(text(f"rho({odd})")) == 0
        except MathDomainError as error:
            assert "Try another number" in error.message


@pytest.mark.parametrize("seed", range(40))
def test_curves(seed):
    rng = random.Random(seed)
    p, a, b = rng.choice(PRIMES[:8]), rng.randint(0, 9), rng.randint(0, 9)
    points = [(x, y) for x in range(p) for y in range(p) if (y * y - x ** 3 - a * x - b) % p == 0]
    if (4 * a ** 3 + 27 * b * b) % p == 0:
        with pytest.raises(MathDomainError):
            run(f"curvepoints({a}, {b}, {p})")
    elif points:
        assert text(f"curvepoints({a}, {b}, {p})") == "{" + ", ".join(map(str, points)) + "}"
        one, two, k = rng.choice(points), rng.choice(points), rng.randint(0, 30)
        assert text(f"curveadd({a}, {b}, {p}, {one}, {two})") == written(add(a, p, one, two))
        out = None
        for _ in range(k):
            out = add(a, p, out, one)
        assert text(f"curvetimes({a}, {b}, {p}, {one}, {k})") == written(out)


@pytest.mark.parametrize("seed", range(40))
def test_fields_and_pieces(seed):
    rng = random.Random(seed)
    a, b, modulus = rng.randint(0, 255), rng.randint(0, 255), rng.choice((283, 285))
    assert text(f"fieldmul({a}, {b}, {modulus})") == str(times(a, b, modulus))
    p, k = rng.choice(PRIMES), rng.randint(1, 4)
    curve = [rng.randrange(p) for _ in range(k)]
    pieces = ", ".join(f"({x}, {sum(c * x ** i for i, c in enumerate(curve)) % p})" for x in rng.sample(range(1, p), k))
    assert text(f"secret({p}, {pieces})") == str(curve[0])


@pytest.mark.parametrize("line", ["fermatsplit(8051)", "rho(8051)", "rsa(61, 53, 17)", "millerrabin(561, 2)"])
def test_each_step_with_numbers_is_true(line):
    formulas = [step["text"] for step in run(line).to_dict()["steps"] if "text" in step]
    checked = [eval("==".join(f.replace("^", "**").replace(")(", ")*(").split("="))) for f in formulas if re.fullmatch(r"[\d+*/^() =-]+", f) and "=" in f]
    assert checked and all(checked), formulas


def test_big_numbers():
    assert text("millerrabin(170141183460469231731687303715884105727)") == "probably prime"  # 2^127 - 1
    assert text("millerrabin(170141183460469231731687303715884105729)") == "composite"
    assert int(text("rho(1000036000099)")) in (1000003, 1000033) and order(2, 29) == 28
    assert text("curvetimes(2, 2, 17, (5, 1), 1000000)") == text(f"curvetimes(2, 2, 17, (5, 1), {1000000 % 19})")
    assert math.gcd(3233, int(text("powmod(2, 1560, 3233)")) - 1) > 1


@pytest.mark.parametrize("line", ["xor(-1, 3)", "affine(13, 1)", "fermattest(10, 3)", "millerrabin(9, 1)", "dlog(2, 1, 4)", "diffie(5, 23, 0, 15)", "rsa(5, 5, 3)", "rsa(5, 7, 3)", "rsa(4, 7, 5)", "legendre(3, 15)",
                                  "squarerests(1)", "squarerests(5000)", "fermatsplit(8)", "rho(97)", "curvepoints(0, 0, 7)", "curvepoints(1, 1, 9)", "curveadd(2, 2, 17, (5, 2), (6, 3))", "curveadd(2, 2, 17, 5, 6)",
                                  "curvetimes(2, 2, 17, (5, 1), -1)", "fieldmul(9, 3, 11)", "secret(17, (1, 8), (1, 10))", "secret(17, (0, 8), (1, 10))", "secret(16, (1, 8))"])
def test_errors_belong_to_the_family(line):
    with pytest.raises((MathDomainError, MathLimitError, MathShapeError)) as caught:
        run(line)
    assert isinstance(caught.value, SparkQuillError) and caught.value.message
