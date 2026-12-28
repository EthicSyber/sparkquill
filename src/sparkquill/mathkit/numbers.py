"""Whole numbers, counting and statistics. Mirrors ``web/assets/js/core/math/numbers.js``."""
from __future__ import annotations

import math

from ..errors import MathConvergenceError, MathDomainError, MathLimitError

MAX_FACTOR_BITS = 80
_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)


def is_prime(n: int) -> bool:
    """Miller and Rabin's test. With these bases it is certain below 3.3 * 10^24."""
    if n < 2:
        return False
    if n.bit_length() > 81:
        raise MathLimitError("That number is too large to test for certain.")
    for p in _BASES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in _BASES:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def factorize(n: int) -> list[tuple[int, int]]:
    """The primes of ``n`` and how often each comes, smallest first."""
    if n < 1:
        raise MathDomainError("Only whole numbers from 1 up have prime factors.")
    if n.bit_length() > MAX_FACTOR_BITS:
        raise MathLimitError("That number is too large to take apart.")
    out: dict[int, int] = {}
    f = 2
    while f < 1000 and f * f <= n:
        while n % f == 0:
            out[f] = out.get(f, 0) + 1
            n //= f
        f += 1 if f == 2 else 2
    todo = [n] if n > 1 else []
    while todo:
        m = todo.pop()
        if is_prime(m):
            out[m] = out.get(m, 0) + 1
            continue
        d = _rho(m)
        todo += [d, m // d]
    return sorted(out.items())


def _rho(n: int) -> int:
    """Pollard's rho: some factor of a number that is not prime."""
    root = math.isqrt(n)
    if root * root == n:
        return root
    for c in range(1, 50):
        x = y = 2
        steps = 0
        while True:
            part = 1
            keep = (x, y)
            for _ in range(64):
                x = (x * x + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                part = part * abs(x - y) % n
            steps += 64
            d = math.gcd(part, n)
            if d == n or part == 0:
                x, y = keep
                d = 1
                while d == 1:
                    x = (x * x + c) % n
                    y = (y * y + c) % n
                    y = (y * y + c) % n
                    d = math.gcd(abs(x - y), n)
                break
            if d > 1:
                break
            if steps > 4_000_000:
                raise MathLimitError("That number is too hard to take apart.")
        if d != n:
            return d
    raise MathLimitError("That number is too hard to take apart.")


def divisors(n: int) -> list[int]:
    out = [1]
    for p, k in factorize(n):
        out = [d * p ** j for d in out for j in range(k + 1)]
        if len(out) > 2000:
            raise MathLimitError("That number has too many divisors to list.")
    return sorted(out)


def primes(low: int, high: int) -> list[int]:
    if high - low > 20000 or high > 10 ** 12:
        raise MathLimitError("That range is too large.")
    out = [n for n in range(max(2, low), high + 1) if is_prime(n)]
    if len(out) > 1000:
        raise MathLimitError("There are more than 1000 primes in that range.")
    return out


def egcd(a: int, b: int) -> tuple[int, int, int]:
    """``g, s, t`` with ``g = gcd(a, b) = s*a + t*b``."""
    s0, s1, t0, t1 = 1, 0, 0, 1
    while b:
        q = a // b
        a, b = b, a - q * b
        s0, s1 = s1, s0 - q * s1
        t0, t1 = t1, t0 - q * t1
    return (-a, -s0, -t0) if a < 0 else (a, s0, t0)


def mod_inverse(a: int, n: int) -> int:
    if n < 2:
        raise MathDomainError("The modulus must be 2 or more.")
    g, s, _ = egcd(a % n, n)
    if g != 1:
        raise MathDomainError(f"{a} has no inverse modulo {n}: they share the factor {g}.")
    return s % n


def power_mod(a: int, b: int, n: int) -> int:
    if n < 1:
        raise MathDomainError("The modulus must be 1 or more.")
    if b < 0:
        a, b = mod_inverse(a, n), -b
    out, a = 1 % n, a % n
    while b:
        if b % 2:
            out = out * a % n
        a = a * a % n
        b //= 2
    return out


def totient(n: int) -> int:
    out = n
    for p, _ in factorize(n):
        out = out // p * (p - 1)
    return out


def crt(rests: list[int], mods: list[int]) -> tuple[int, int]:
    """The smallest number with these remainders, and after how much it repeats."""
    x, m = 0, 1
    for r, n in zip(rests, mods):
        if n < 1:
            raise MathDomainError("Every modulus must be 1 or more.")
        g, s, _ = egcd(m, n)
        if (r - x) % g:
            raise MathDomainError("No number has all of those remainders.")
        x += m * ((r - x) // g * s % (n // g))
        m = m // g * n
        x %= m
    return x, m


def order_mod(a: int, n: int) -> int:
    """How often ``a`` is multiplied by itself until it is 1 modulo ``n``."""
    if n < 2 or math.gcd(a, n) != 1:
        raise MathDomainError(f"{a} never becomes 1 modulo {n}.")
    k = totient(n)
    for p, times in factorize(k):
        for _ in range(times):
            if power_mod(a, k // p, n) == 1:
                k //= p
    return k


def primitive_root(n: int) -> int:
    if n > 10 ** 9:
        raise MathLimitError("That number is too large.")
    if n < 2:
        raise MathDomainError("The modulus must be 2 or more.")
    size = totient(n)
    for g in range(1, n + 1):
        if math.gcd(g, n) == 1 and order_mod(g, n) == size:
            return g
        if g > 1000:
            break
    raise MathDomainError(f"There is no primitive root modulo {n}.")


def to_base(n: int, base: int) -> str:
    if not 2 <= base <= 36:
        raise MathDomainError("The base must be from 2 to 36.")
    if n == 0:
        return "0"
    out = ""
    rest = abs(n)
    while rest:
        out = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[rest % base] + out
        rest //= base
    return ("-" if n < 0 else "") + out


def fibonacci(n: int) -> int:
    if not 0 <= n <= 10000:
        raise MathLimitError("The position must be from 0 to 10000.")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def permutations(n: int, k: int) -> int:
    _count(n, k)
    out = 1
    for i in range(k):
        out *= n - i
    return out


def combinations(n: int, k: int) -> int:
    _count(n, k)
    k = min(k, n - k)
    out = 1
    for i in range(k):
        out = out * (n - i) // (i + 1)
    return out if k >= 0 else 0


def _count(n: int, k: int) -> None:
    if n < 0 or k < 0:
        raise MathDomainError("Counting needs whole numbers from 0 up.")
    if n > 5000:
        raise MathLimitError("That number is too large.")


# --- distributions ------------------------------------------------------------

def _lgamma(x: float) -> float:
    """The logarithm of the gamma function (Lanczos), the same in both languages."""
    if x < 0.5:
        return math.log(math.pi / math.sin(math.pi * x)) - _lgamma(1 - x)
    g = (0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905,
         -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7)
    x -= 1
    s = g[0]
    for i in range(1, 9):
        s += g[i] / (x + i)
    t = x + 7.5
    return 0.5 * math.log(2 * math.pi) + (x + 0.5) * math.log(t) - t + math.log(s)


def gamma_lower(a: float, x: float) -> float:
    """The regularized lower incomplete gamma function P(a, x)."""
    if x <= 0:
        return 0.0
    front = math.exp(a * math.log(x) - x - _lgamma(a))
    if x < a + 1:
        term = total = 1 / a
        for n in range(1, 2000):
            term *= x / (a + n)
            total += term
            if abs(term) < abs(total) * 1e-16:
                return min(1.0, total * front)
        raise MathConvergenceError("The probability does not settle on a value.")
    b = x + 1 - a
    c = 1e300
    d = 1 / b
    h = d
    for i in range(1, 2000):
        an = -i * (i - a)
        b += 2
        d = 1 / (an * d + b or 1e-300)
        c = b + an / c or 1e-300
        h *= d * c
        if abs(d * c - 1) < 1e-16:
            return 1 - front * h
        if i > 500 and abs(d * c - 1) < 1e-12:
            return 1 - front * h
    raise MathConvergenceError("The probability does not settle on a value.")


def beta_lower(a: float, b: float, x: float) -> float:
    """The regularized incomplete beta function I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    if x > (a + 1) / (a + b + 2):
        return 1 - beta_lower(b, a, 1 - x)
    front = math.exp(_lgamma(a + b) - _lgamma(a) - _lgamma(b) + a * math.log(x) + b * math.log(1 - x)) / a
    c, d = 1.0, 1 / (1 - (a + b) * x / (a + 1) or 1e-300)
    h = d
    for m in range(1, 5000):
        up = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        d = 1 / (1 + up * d or 1e-300)
        c = 1 + up / c or 1e-300
        h *= d * c
        up = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1 / (1 + up * d or 1e-300)
        c = 1 + up / c or 1e-300
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            return front * h
    raise MathConvergenceError("The probability does not settle on a value.")


def normal_cdf(z: float) -> float:
    if abs(z) == math.inf:
        return 1.0 if z > 0 else 0.0
    half = gamma_lower(0.5, z * z / 2) / 2
    return 0.5 + half if z >= 0 else 0.5 - half


def normal_inverse(p: float) -> float:
    if not 0 < p < 1:
        raise MathDomainError("A probability here must be between 0 and 1.")
    if p == 0.5:
        return 0.0
    low, high = -40.0, 40.0
    for _ in range(200):
        mid = (low + high) / 2
        if normal_cdf(mid) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def t_cdf(t: float, df: float) -> float:
    if not 0 < df < math.inf:
        raise MathDomainError("The degrees of freedom must be a number above 0.")
    tail = beta_lower(df / 2, 0.5, df / (df + t * t)) / 2
    return 1 - tail if t > 0 else tail


def t_inverse(p: float, df: float) -> float:
    if not 0 < p < 1:
        raise MathDomainError("A probability here must be between 0 and 1.")
    if p == 0.5:
        return 0 * t_cdf(0, df)
    if p < 0.5:
        return -t_inverse(1 - p, df)
    low, high = 0.0, 2.0
    while t_cdf(high, df) < p and high < 1e12:
        high *= 2
    for _ in range(100):
        mid = (low + high) / 2
        if t_cdf(mid, df) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def chi2_cdf(x: float, df: float) -> float:
    if not 0 < df < math.inf:
        raise MathDomainError("The degrees of freedom must be a number above 0.")
    return gamma_lower(df / 2, x / 2)


def chi2_inverse(p: float, df: float) -> float:
    if not 0 < p < 1:
        raise MathDomainError("A probability here must be between 0 and 1.")
    low, high = 0.0, 1.0
    while chi2_cdf(high, df) < p and high < 1e12:
        high *= 2
    for _ in range(100):
        mid = (low + high) / 2
        if chi2_cdf(mid, df) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2
