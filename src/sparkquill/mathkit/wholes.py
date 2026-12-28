"""Whole numbers step by step: divisors, primes, the numbers on a clock, and check digits.

Mirrors ``web/assets/js/core/math/wholes.js``. The plain calculations are in ``numbers.py``. Every function whose name doesn't start
with ``_`` gives back a value, steps, a note and a table.
"""
from __future__ import annotations

import math

from ..errors import MathDomainError, MathLimitError
from . import numbers as nt
from .data import _is, _plus

MAX_ROWS = 40       # longer tables and lists of steps are cut off
MAX_LISTED = 60     # so many solutions or pairs are shown one by one
MAX_SIEVE = 5_000_000
NO_SOLUTION = ("word", "no solution")


def _w(n: int) -> tuple:
    return ("num", str(n)) if n >= 0 else ("neg", ("num", str(-n)))


def _times(*trees: tuple) -> tuple:
    trees = tuple(t for t in trees if t != ("num", "1")) or (("num", "1"),)
    return trees[0] if len(trees) == 1 else ("mul", *trees)


def _power(p: int, k: int) -> tuple:
    return _w(p) if k == 1 else ("pow", _w(p), _w(k))


def _built(parts: list[tuple[int, int]]) -> tuple:
    return _times(*(_power(p, k) for p, k in parts))


def _mixed(a: int, s: int, b: int, t: int) -> tuple:
    """s * a + t * b"""
    last = ("mul", _w(abs(t)), _w(b))
    return ("add", ("mul", _w(s), _w(a)), ("neg", last) if t < 0 else last)


def _with_rest(a: int, b: int) -> tuple:
    """a = q * b + r"""
    q, r = a // b, a % b
    return _is(_w(a), ("add", ("mul", _w(q), _w(b)), _w(r)) if r else ("mul", _w(q), _w(b)))


def _several(ns: list[int]) -> str:
    return " and ".join([", ".join(map(str, ns[:-1])), str(ns[-1])]) if len(ns) > 1 else str(ns[0])


# --- dividing ------------------------------------------------------------------

def rest(a: int, n: int) -> tuple:
    """What's left over when you divide a by n."""
    if not n:
        raise MathDomainError("You can't divide by 0.")
    return a % n, [(f"Take away {abs(n)} as often as it fits." if a >= 0 else f"Look for the largest multiple of {abs(n)} that isn't above {a}.", _with_rest(a, n))], "", None


def _euclid(a: int, b: int) -> list[tuple]:
    steps = []
    while b:
        steps.append((f"Divide {a} by {b}. {f'The rest is {a % b}.' if a % b else 'Nothing is left over.'}", _with_rest(a, b)))
        a, b = b, a % b
    return steps[:MAX_ROWS]


def common(ns: list[int]) -> tuple:
    """The largest common divisor, by Euclid's algorithm."""
    ns = [abs(n) for n in ns]
    out, steps = ns[0], []
    for n in ns[1:]:
        low, high = sorted((out, n))
        out = math.gcd(low, high)
        if low:
            steps += [*_euclid(high, low), (f"The last number you divided by is the largest one that divides both {high} and {low}: {out}.", None)]
    return out, steps[:MAX_ROWS], "", None


def multiple(ns: list[int]) -> tuple:
    """The smallest common multiple."""
    ns = [abs(n) for n in ns]
    out, steps = ns[0], []
    for n in ns[1:]:
        if not out or not n:
            return 0, [], "", None
        g, before = math.gcd(out, n), out
        out = out // g * n
        steps.append((f"{before} and {n} share {g}, so divide their product by it." if g > 1 else f"{before} and {n} share no factor above 1, so multiply them.",
                      _is(("div", ("mul", _w(before), _w(n)), _w(g)) if g > 1 else ("mul", _w(before), _w(n)), _w(out))))
    return out, steps, "", None


def mix(a: int, b: int) -> tuple:
    """The largest common divisor as a sum of multiples of a and b."""
    g, s, t = nt.egcd(a, b)
    rows, steps = [(a, 1, 0), (b, 0, 1)], []
    while rows[-1][0] and len(rows) < MAX_ROWS:
        one, two = rows[-2:]
        q = one[0] // two[0]
        steps.append((f"Take {'' if q == 1 else f'{q} times '}the row of {two[0]} away from the row of {one[0]}.", _with_rest(one[0], two[0])))
        rows.append(tuple(x - q * y for x, y in zip(one, two)))
    if g:
        steps.append(("The row above the 0 has the answer.", _is(_w(g), _mixed(a, s, b, t))))
    table = {"head": ["Number", f"times {a}", f"times {b}"], "rows": [[str(v) for v in row] for row in rows]} if b else None
    return (g, s, t), steps, f"{g} = {s}*{a} {'-' if t < 0 else '+'} {abs(t)}*{b}", table


def digits(n: int, base: int) -> tuple:
    """A number with the digits of another base."""
    out = nt.to_base(n, base)
    steps, left = [], abs(n)
    while left and len(steps) < MAX_ROWS:
        name = nt.to_base(left % base, base)
        steps.append((f"Divide {left} by {base}. The rest is {left % base}{f', and that is the digit {name}' if left % base > 9 else ''}.", _with_rest(left, base)))
        left //= base
    if steps:
        steps.append((f"Read the rests from the last one to the first one: {out.lstrip('-')}.", None))
    return out, steps, "", None


def pairs(a: int, b: int, c: int) -> tuple:
    """All the whole numbers x and y with a x + b y = c: a pair to start with, and how far to go from there."""
    if not a or not b:
        raise MathDomainError("The numbers in front of x and y can't be 0.")
    g = math.gcd(a, b)
    if c % g:
        return NO_SOLUTION, [(f"{g} divides both {a} and {b}, so it divides everything on the left side. But it doesn't divide {c}.", None)], "", None
    a, b, c = a // g, b // g, c // g
    steps = [(f"Divide everything by {g}: {a}x {'-' if b < 0 else '+'} {abs(b)}y = {c}.", None)] if g > 1 else []
    _, s, t = nt.egcd(a, b)
    steps.append((f"{a} and {b} share no factor, so some mix of them is 1.", _is(_w(1), _mixed(a, s, b, t))))
    if c != 1:
        steps.append((f"Multiply by {c}.", _is(_w(c), _mixed(a, s * c, b, t * c))))
    x = s * c % abs(b)
    y = (c - a * x) // b
    go, down = abs(b), a if b > 0 else -a
    steps.append((f"Other solutions: x goes up by {go}, and y goes {'down' if down > 0 else 'up'} by {abs(down)}. The one with the smallest x from 0 up:", _is(_w(c), _mixed(a, x, b, y))))
    note = ""
    if a > 0 and b > 0:
        many = y // a + 1 if y >= 0 else 0
        note = f"{many} of them {'has' if many == 1 else 'have'} no negative number." if many else "Every solution has a negative number."
    return ((x, go), (y, -down)), steps, note, None


# --- primes --------------------------------------------------------------------

def _root(n: int) -> int:
    return math.isqrt(n)


def prime(n: int) -> tuple:
    """Whether n is prime, and why."""
    out = nt.is_prime(n)
    if n < 2:
        return out, [("Prime numbers start at 2.", None)], "", None
    small = next((p for p in range(2, min(_root(n), 1000) + 1) if n % p == 0), None)
    if small:
        why = (f"{small} divides it.", _is(_w(n), ("mul", _w(small), _w(n // small))))
    elif n < 4:
        why = (f"Only 1 and {n} divide it.", None)
    elif n < 10 ** 6:
        r = _root(n)
        tried = [p for p in range(2, r + 1) if nt.is_prime(p)]
        listed = _several(tried) if len(tried) <= 12 else f"the {len(tried)} primes up to {r}"
        why = (f"If it had a divisor, one of them would be at most {r}, because {r + 1}*{r + 1} is more than {n}. {listed[0].upper() + listed[1:]} {'divides' if len(tried) == 1 else 'divide'} it with a rest.", None)
    else:
        why = ("A test with powers is certain for numbers of this size. It says that nothing divides it." if out else "A test with powers says that something divides it, without telling what.", None)
    return out, [why], "", None


def _taken_apart(n: int) -> tuple[list[tuple[int, int]], list[tuple]]:
    parts, steps, left = nt.factorize(n), [], n
    for p, k in parts:
        if left == p and k == 1:
            steps.append((f"{p} is prime.", None))
            break
        after = left // p ** k
        steps.append((f"Divide {left} by {p} as often as it works: {'once' if k == 1 else 'twice' if k == 2 else f'{k} times'}.", _is(_w(left), _times(_power(p, k), _w(after)))))
        left = after
    return parts, steps


def factors(n: int) -> tuple:
    """The primes of a number, as a product."""
    if abs(n) < 2:
        return _w(n), [], "", None
    parts, steps = _taken_apart(abs(n))
    return ("neg", _built(parts)) if n < 0 else _built(parts), steps, "", None


def _positive(n: int, what: str) -> list[tuple[int, int]]:
    if n < 1:
        raise MathDomainError("Every whole number divides 0." if n == 0 else f"This needs a whole number from 1 up to {what}.")
    return nt.factorize(n)


def _apart_step(n: int, parts: list[tuple[int, int]]) -> list[tuple]:
    return [("Write it with primes.", _is(_w(n), _built(parts)))] if n > 1 else []


def divisor_count(n: int) -> tuple:
    parts = _positive(n, "count the divisors")
    out = math.prod(k + 1 for _, k in parts)
    steps = _apart_step(n, parts)
    if parts:
        steps.append(("A divisor takes each prime from 0 times up to as often as it's there. That's one choice more than the exponent.", _is(_times(*(_w(k + 1) for _, k in parts)), _w(out))))
    return out, steps, "", None


def divisor_sum(n: int) -> tuple:
    parts = _positive(n, "add up the divisors")
    out = math.prod((p ** (k + 1) - 1) // (p - 1) for p, k in parts)
    steps = _apart_step(n, parts)
    if parts:
        sums = [("add", *(_w(p ** j) for j in range(k + 1))) if k <= 8 else _w((p ** (k + 1) - 1) // (p - 1)) for p, k in parts]
        steps.append(("Add up the powers of each prime, and multiply the sums. If you multiply out the brackets, every divisor comes up once.", _is(_times(*sums), _w(out))))
    less = out - n
    kind = "so it's perfect" if less == n else "less than the number" if less < n else "more than the number"
    return out, steps, f"Without {n} itself, they add up to {less}, {kind}.", None


def divisors(n: int) -> tuple:
    out = nt.divisors(abs(n))
    return out, divisor_count(abs(n))[1], f"There {'is' if len(out) == 1 else 'are'} {len(out)}.", None


def strangers(n: int) -> tuple:
    """Euler's function: how many numbers from 1 to n share no factor with it."""
    out = nt.totient(n)
    parts = nt.factorize(n)
    steps = _apart_step(n, parts)
    if parts:
        rows = [tree for p, k in parts for tree in (_power(p, k - 1) if k > 1 else _w(1), ("group", "(", ")", ("add", _w(p), _w(-1))))]
        steps.append(("For a power of a prime, one in p numbers is a multiple of p, and all the others stay. Multiply that for all the primes.", _is(_times(*rows), _w(out))))
    return out, steps, "", None


def _sieve(n: int) -> bytearray:
    keep = bytearray([1]) * (n + 1)
    keep[:2] = b"\0" * min(2, n + 1)
    for p in range(2, _root(n) + 1):
        if keep[p]:
            keep[p * p::p] = bytes(len(range(p * p, n + 1, p)))
    return keep


def prime_count(n: int) -> tuple:
    """How many primes there are up to n."""
    if n > MAX_SIEVE:
        raise MathLimitError(f"This crosses out the multiples one by one, so it works up to {MAX_SIEVE}.")
    out = sum(_sieve(n)) if n > 1 else 0
    steps = [(f"Write down the numbers from 2 to {n}. Cross out the multiples of each prime up to {_root(n)}, and count what's left.", None)] if n > 3 else []
    return out, steps, f"n/ln(n) says about {math.floor(n / math.log(n) + 0.5)}." if n > 9 else "", None


def in_factorial(n: int, p: int) -> tuple:
    """How often the prime p goes into n!."""
    if n < 0:
        raise MathDomainError("A factorial needs a whole number from 0 up.")
    if not nt.is_prime(p):
        raise MathDomainError(f"{p} isn't prime.")
    if n > 10 ** 15:
        raise MathLimitError("That number is too large.")
    found, q = [], p
    while q <= n:
        found.append((q, n // q))
        q *= p
    out = sum(k for _, k in found)
    steps = [(f"{k} of the numbers from 1 to {n} {'is' if k == 1 else 'are'} divisible by {q}. {'Each one brings one more.' if i else 'Each one brings at least one.'}", None) for i, (q, k) in enumerate(found)]
    if len(found) > 1:
        steps.append(("Add them up.", _is(_plus([_w(k) for _, k in found]), _w(out))))
    return out, steps[:MAX_ROWS], f"So {n}! ends in {out} zero{'' if out == 1 else 's'}." if p == 5 else "", None


def goldbach(n: int) -> tuple:
    """The ways to write an even number as a sum of two primes."""
    if n < 4 or n % 2:
        raise MathDomainError("This needs an even number from 4 up.")
    if n > 1000:
        raise MathLimitError("This works up to 1000.")
    keep = _sieve(n)
    found = [(p, n - p) for p in range(2, n // 2 + 1) if keep[p] and keep[n - p]]
    note = f"There {'is 1 way' if len(found) == 1 else f'are {len(found)} ways'}. Nobody knows whether every even number from 4 up has one."
    return found, [], note, None


# --- numbers on a clock ----------------------------------------------------------

def power_rest(a: int, b: int, n: int) -> tuple:
    """The rest of a^b, by squaring."""
    out = nt.power_mod(a, b, n)
    if b < 2 or n < 2:
        return out, [], "", None
    bits = [k for k in range(b.bit_length()) if b >> k & 1]
    rows, need, now = [], [], a % n
    for k in range(min(b.bit_length(), MAX_ROWS)):
        used = k in bits
        rows.append([str(2 ** k), str(now), "yes" if used else ""])
        if used:
            need.append(now)
        now = now * now % n
    steps = [(f"Square again and again, starting with {a % n}, and keep only the rest after dividing by {n}. The table has a^1, a^2, a^4 and so on.", None),
             ("Write the exponent as a sum of powers of 2.", _is(_w(b), _plus([_w(2 ** k) for k in reversed(bits)])))]
    if len(bits) <= 12 and b.bit_length() <= MAX_ROWS:
        said = "*".join(map(str, need))
        steps.append((f"Multiply the rests of these powers: {said}. The rest is {out}." if len(need) > 1 else f"It's one of them, so the rest is {out}.", None))
    return out, steps, "", {"head": ["Exponent", "Rest", "Needed"], "rows": rows}


def undo(a: int, n: int) -> tuple:
    """The number that undoes multiplying by a, modulo n."""
    out = nt.mod_inverse(a, n)
    r = a % n
    _, s, t = nt.egcd(r, n)
    steps = [(f"{a} and {r} leave the same rest, so use {r}.", None)] if r != a else []
    if r > 1:
        steps += _euclid(n, r)
        steps.append(("Go back through these lines, and you get 1 as a mix of both numbers.", _is(_w(1), _mixed(r, s, n, t))))
        steps.append((f"The multiple of {n} doesn't count, so {s} undoes it{f'. Add {n} to get {out}' if s < 0 else ''}.", None))
    return out, steps, f"{r}*{out} = {r * out} = {r * out // n}*{n} + 1", None


def clocks(rests: list[int], mods: list[int]) -> tuple:
    """The number with these rests, and after how much it repeats."""
    x, m = nt.crt(rests, mods)
    at, go, steps = rests[0] % mods[0], mods[0], [(f"Start with {rests[0] % mods[0]}. It has the rest {rests[0] % mods[0]} for {mods[0]}.", None)]
    for r, n in zip(rests[1:], mods[1:]):
        now, big = nt.crt([at, r], [go, n])
        jumps = (now - at) // go
        shown = ", ".join(str(at + go * k) for k in range(jumps + 1)) if jumps <= 12 else f"{at}, {at + go}, ..., {now}"
        steps.append((f"Go on in steps of {go}, so the rests from before stay. Stop at the rest {r % n} for {n}: {shown}.", None))
        at, go = now, big
    return x, steps[:MAX_ROWS], f"It repeats every {m}.", None


def solve_rest(a: int, b: int, n: int) -> tuple:
    """Every x from 0 to n - 1 for which a x and b leave the same rest."""
    if n < 1:
        raise MathDomainError("The modulus must be 1 or more.")
    g = math.gcd(a, n)
    if b % g:
        return NO_SOLUTION, [(f"{g} divides both {a} and {n}, so it would have to divide {b}. It doesn't.", None)], "", None
    if g > MAX_LISTED:
        raise MathLimitError(f"There are more than {MAX_LISTED} solutions.")
    small, left, size = a // g, b // g, n // g
    steps = [(f"{g} divides all three numbers. Divide by it: {small}x and {left} have the same rest for {size}.", None)] if g > 1 else []
    back = nt.mod_inverse(small, size) if size > 1 else 0
    x = left * back % size
    if size > 1:
        steps.append((f"{back} undoes multiplying by {small}, because {small}*{back} leaves the rest 1 for {size}.", None))
        steps.append((f"Multiply {left} by {back}, and keep the rest: x = {x}.", _with_rest(left * back, size)))
    if g > 1:
        steps.append((f"For {n}, there are {g} solutions, always {size} apart.", None))
    return [x + size * k for k in range(g)], steps, f"Every solution is {f'{x} + ' if x else ''}{size}k with a whole number k.", None


def cycle_length(a: int, n: int) -> tuple:
    """How often you multiply by a until you're back at 1."""
    out = nt.order_mod(a, n)
    rows, now = [], 1
    for k in range(1, min(out, MAX_ROWS) + 1):
        now = now * a % n
        rows.append([str(k), str(now)])
    return out, [(f"Multiply by {a} again and again, and keep the rest for {n}, until it's 1.", None)], "", {"head": ["Exponent", "Rest"], "rows": rows}


def times_table(n: int) -> tuple:
    """The multiplication table of the rests from 1 to n - 1."""
    if not 2 <= n <= 24:
        raise MathLimitError("The modulus must be from 2 to 24.")
    rows = [[a * b % n for b in range(1, n)] for a in range(1, n)]
    units = [a for a in range(1, n) if math.gcd(a, n) == 1]
    note = ("Every row has each rest once, because the modulus is prime." if len(units) == n - 1
            else f"Only the rows of {_several(units)} have a 1. The others share a factor with {n}." if len(units) > 1 else f"Only the row of 1 has a 1. The others share a factor with {n}.")
    return rows, [], note, {"head": ["*", *map(str, range(1, n))], "rows": [[str(a), *map(str, row)] for a, row in enumerate(rows, 1)]}


# --- check digits ----------------------------------------------------------------

def _digits_of(n: int, most: int) -> list[int]:
    if n < 0:
        raise MathDomainError("This needs a row of digits.")
    if n >= 10 ** most:
        raise MathLimitError(f"This takes at most {most} digits.")
    return [int(d) for d in str(n)]


def _check_digit(n: int, given: list[int], change, how: str) -> tuple:
    counted = [change(d) if (len(given) - i) % 2 else d for i, d in enumerate(given)]
    s = sum(counted)
    out = -s % 10
    steps = [(how, None), ("Add everything up.", _is(_plus([_w(v) for v in counted]), _w(s))),
             (f"The check digit fills it up to the next number that ends in 0: {s} + {out} = {s + out}." if out else f"{s} ends in 0 already, so the check digit is 0.", None)]
    return out, steps, f"The whole number is {n}{out}.", {"head": ["Digit", "Counted as"], "rows": [[str(d), str(c)] for d, c in zip(given, counted)]}


def luhn(n: int) -> tuple:
    """The check digit of a credit card, by Luhn's method."""
    how = "Start at the right end, and double every second digit, beginning with the last one. If that's more than 9, take away 9."
    return _check_digit(n, _digits_of(n, 30), lambda d: 2 * d - 9 if d > 4 else 2 * d, how)


def barcode(n: int) -> tuple:
    """The check digit of a barcode or an ISBN with 13 digits."""
    how = "Start at the right end, and count every second digit three times, beginning with the last one."
    return _check_digit(n, _digits_of(n, 17), lambda d: 3 * d, how)
