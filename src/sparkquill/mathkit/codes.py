"""Finite fields, and codes that find and repair mistakes.

Polynomials over a clock are lists of numbers, the constant first, as in rings.py. A word of a code is a list of numbers from a clock.
A function gives back its value, the steps in words, a note and a table, as in rings.py. Mirrored in web/assets/js/core/math/codes.js.
"""
from __future__ import annotations

import itertools

from ..errors import MathDomainError, MathLimitError, MathShapeError
from .numbers import factorize
from .rings import MAX_SHOWN, _add, _all_monic, _divide, _divisors, _factors, _fits, _mul, _prime_clock, _say, _some, _text, _trim
from .symmetry import _s

MAX_FIELD = 1024        # members of a finite field
MAX_LENGTH = 32         # numbers in a word of a code
MAX_WORDS = 5000        # words of a code that are written down one by one
MAX_SENT = 12           # numbers of a word that is repaired by trying
MAX_EXPONENT = 10 ** 12

TO_DIVIDE = "To divide, every number except 0 needs a partner"


def _row(xs) -> str:
    return f"[{', '.join(str(x) for x in xs)}]"


# --- finite fields ------------------------------------------------------------

def _phi(n: int) -> int:
    for p, _ in factorize(n):
        n = n // p * (p - 1)
    return n


def finite_field(q: int) -> tuple:
    if not 2 <= q <= MAX_FIELD:
        raise MathLimitError(f"From 2 to {MAX_FIELD} members.")
    found = factorize(q)
    if len(found) > 1:
        return ("word", "no field"), [_say(f"{q} = {' * '.join(str(p) if k == 1 else f'{p}^{k}' for p, k in found)}. The number of members of a field is always a power of one prime number.")], ""
    p, n = found[0]
    if n == 1:
        steps = [_say(f"{p} is a prime number, so the clock Z_{p} is a field.")]
    else:
        f = next(f for f in _all_monic(p, n) if f[0] and sum(k for _, k in _factors(f, p)) == 1)
        steps = [_say(f"{q} = {p}^{n}. Take the rests of polynomials over Z_{p} after dividing by {_text(f, 'x')}, which is irreducible.")]
    steps.append(_say(f"Without 0, {_s(q - 1, 'member')} {'is' if q == 2 else 'are'} left. With times, they're a clock: {_phi(q - 1)} of them {'makes' if _phi(q - 1) == 1 else 'make'} all others as powers."))
    steps.append(_say(f"The sizes of the fields inside: {', '.join(str(p ** d) for d in _divisors(n))}. There's one for each divisor of {n}."))
    return ("word", "a field"), steps, f"Every field with {q} members is this one with other names."


def _small_ring(f: list, n: int) -> int:
    _prime_clock(n, TO_DIVIDE)
    if len(f) < 2:
        raise MathDomainError("The polynomial that you divide by needs a degree of 1 or more.")
    return n ** (len(f) - 1)


def power_table(g: list, f: list, n: int, x: str) -> tuple:
    _fits(f, g)
    size = _small_ring(f, n)
    if size > MAX_FIELD:
        raise MathLimitError(f"Up to {MAX_FIELD} members.")
    start = here = _divide(g, f, n)[1]
    seen, rows = {}, []
    k = 1
    while here != [1]:
        if tuple(here) in seen:
            raise MathDomainError(f"No power of {_text(start, x)} is 1, because it has no inverse here.")
        seen[tuple(here)] = k
        rows.append([str(k), _text(here, x)])
        here, k = _divide(_mul(here, start, n), f, n)[1], k + 1
    rows.append([str(k), "1"])
    steps = []
    if sum(m for _, m in _factors(f, n)) == 1:
        steps.append(_say(f"The rests are a field with {size} members, so every order divides {size - 1}."))
        steps.append(_say(f"{k} = {size - 1}: the powers are all members except 0." if k == size - 1 else f"{size - 1} / {k} = {(size - 1) // k}, so the powers are only a part of the field."))
    else:
        steps.append(_say(f"{_text(f, x)} isn't irreducible, so the rests aren't a field. But {_text(start, x)} has an inverse, and some power is 1."))
    return str(k), steps, "", {"head": ["Power", "Rest"], "rows": rows[:MAX_SHOWN]}


def _raise(g: list, k: int, f: list, n: int) -> list:
    out, base = _divide([1], f, n)[1], _divide(g, f, n)[1]
    while k:
        if k % 2:
            out = _divide(_mul(out, base, n), f, n)[1]
        base = _divide(_mul(base, base, n), f, n)[1]
        k //= 2
    return out


def rest_power(g: list, k: int, f: list, n: int, x: str) -> tuple:
    _fits(f, g)
    _small_ring(f, n)
    if not 0 <= k <= MAX_EXPONENT:
        raise MathLimitError(f"The exponent can go from 0 to {MAX_EXPONENT} here.")
    steps = []
    here, at = _divide(g, f, n)[1], 1
    parts = []
    while at <= k:
        if k // at % 2:
            parts.append(str(at))
        steps.append(_say(f"Power {at}: {_text(here, x)}"))
        here, at = _divide(_mul(here, here, n), f, n)[1], at * 2
    if len(parts) > 1:
        steps.append(_say(f"{k} = {' + '.join(reversed(parts))}. Multiply these powers, and take the rest."))
    return _text(_raise(g, k, f, n), x), steps, "Square again and again. Each line is the square of the one before."


def smallest_polynomial(g: list, f: list, n: int, x: str) -> tuple:
    """The polynomial over the clock that has this member as a zero, found from its powers with exponents p, p^2 and so on."""
    _fits(f, g)
    _small_ring(f, n)
    if sum(k for _, k in _factors(f, n)) > 1:
        raise MathDomainError(f"{_text(f, x)} isn't irreducible, so the rests aren't a field.")
    start = _divide(g, f, n)[1]
    twins = [start]
    while (after := _raise(twins[-1], n, f, n)) != start:
        twins.append(after)
    made = [[1]]     # a polynomial whose numbers are rests, the constant first
    for c in twins:
        minus = [-v % n for v in c]
        made = [_add(made[i - 1] if i else [0], _divide(_mul(made[i], minus, n), f, n)[1] if i < len(made) else [0], n) for i in range(len(made) + 1)]
    t = "t" if x != "t" else "x"
    steps = [_say(f"Take the power {n} again and again: {', '.join(_text(c, x) for c in twins)}. Then it starts again."),
             _say(f"Multiply {t} - a for {'this member' if len(twins) == 1 else f'these {len(twins)} members'} a. All {x} cancel, and numbers from Z_{n} are left.")]
    return _text(_trim([c[0] for c in made]), t), steps, f"Its degree is {len(twins)}, a divisor of {len(f) - 1}."


# --- words with mistakes ------------------------------------------------------

def _word(xs: list, n: int = 0) -> list:
    if len(xs) > MAX_LENGTH:
        raise MathLimitError(f"Up to {MAX_LENGTH} numbers in a word.")
    return [v % n for v in xs] if n else xs


def hamming(a: list, b: list) -> tuple:
    if len(a) != len(b):
        raise MathShapeError("Both words need the same length.")
    _word(a)
    places = [i for i, (u, v) in enumerate(zip(a, b), 1) if u != v]
    return str(len(places)), [_say(f"They differ at {'place' if len(places) == 1 else 'the places'} {', '.join(map(str, places))}." if places else "They are the same.")], ""


def _stairs(rows: list, n: int) -> list:
    """The rows that are left when each one starts with a 1 of its own."""
    rows, out = [list(r) for r in rows], []
    for c in range(len(rows[0])):
        lead = next((r for r in rows if r[c]), None)
        if lead is None:
            continue
        rows.remove(lead)
        turn = pow(lead[c], -1, n)
        lead = [v * turn % n for v in lead]
        rows = [[(v - r[c] * w) % n for v, w in zip(r, lead)] for r in rows]
        out = [[(v - r[c] * w) % n for v, w in zip(r, lead)] for r in out] + [lead]
    return out


def _weigh(rows: list, n: int) -> list:
    """How many words of the code have which number of places that aren't 0."""
    if n ** len(rows) > MAX_WORDS:
        raise MathLimitError(f"This code has more than {MAX_WORDS} words.")
    many = [0] * (len(rows[0]) + 1)
    words = [[0] * len(rows[0])]
    for r in rows:
        words = [[(v + k * w) % n for v, w in zip(word, r)] for word in words for k in range(n)]
    for word in words:
        many[sum(1 for v in word if v)] += 1
    return many


def _about(length: int, rows: list, n: int, steps: list, note: str) -> tuple:
    many = _weigh(rows, n)
    d = next(w for w, m in enumerate(many) if w and m)
    steps = [*steps, _say(f"The code has {n}^{len(rows)} = {n ** len(rows)} words."),
             _say(f"The smallest number of places that aren't 0 in a word is {d}, so two different words differ in at least {d} places."),
             _say(f"It notices up to {_s(d - 1, 'mistake')}, and it can repair {_s((d - 1) // 2, 'mistake') if d > 2 else 'none'}.")]
    table = {"head": ["Places that aren't 0", "Words"], "rows": [[str(w), str(m)] for w, m in enumerate(many) if m]}
    return [str(length), str(len(rows)), str(d)], steps, note, table


NUMBERS = "The numbers are the length, how many numbers you can choose freely, and the smallest distance."


def code(rows: list, n: int) -> tuple:
    _prime_clock(n, TO_DIVIDE)
    rows = [_word(r, n) for r in rows]
    free = _stairs(rows, n)
    if not free:
        raise MathDomainError("All rows are 0, so the code has only one word.")
    steps = [] if len(free) == len(rows) else [_say(f"Only {len(free)} of the {len(rows)} rows are needed. The others are mixes of them.")]
    return _about(len(rows[0]), free, n, steps, NUMBERS)


def cyclic_code(g: list, length: int, n: int, x: str) -> tuple:
    _fits(g)
    _prime_clock(n, TO_DIVIDE)
    if not 1 <= length <= MAX_LENGTH:
        raise MathLimitError(f"The length can go from 1 to {MAX_LENGTH}.")
    if g == [0]:
        raise MathDomainError("You can't divide by zero.")
    whole = _trim([-1 % n] + [0] * (length - 1) + [1]) if length > 1 else [-1 % n, 1]
    h, r = _divide(whole, g, n)
    if r != [0]:
        raise MathDomainError(f"{_text(g, x)} doesn't divide {_text(whole, x)}. The rest is {_text(r, x)}.", hint="Factors of x^n - 1 make codes of length n: factormod(x^7 - 1, Z_2).")
    k = length - len(g) + 1
    if k < 1:
        raise MathDomainError("This polynomial leaves nothing to choose, so the code has only one word.")
    rows = [[0] * i + g + [0] * (length - len(g) - i) for i in range(k)]
    return _about(length, rows, n, [_say(f"{_text(whole, x)} = ({_text(g, x)}) * ({_text(h, x)}) over Z_{n}."), _say(f"The words are the multiples of {_text(g, x)}, with {k} numbers to choose.")], NUMBERS)


def _checks_for(m: int) -> int:
    return next(r for r in itertools.count(2) if 2 ** r >= m + r + 1)


def _bits(xs: list) -> None:
    if any(v not in (0, 1) for v in xs):
        raise MathDomainError("This needs a list of zeros and ones.")


def check_bits(data: list) -> tuple:
    """Hamming's code: the places 1, 2, 4, 8 and so on are checks, and the data goes into the others."""
    _bits(data)
    r = _checks_for(len(data))
    if len(data) + r > MAX_LENGTH - 1:
        raise MathLimitError(f"Up to {MAX_LENGTH - 1} bits in all.")
    left, word = list(data), []
    for place in range(1, len(data) + r + 1):
        word.append(0 if place & (place - 1) == 0 else left.pop(0))
    steps = [_say(f"The data goes to the places {_some(i for i in range(1, len(word) + 1) if i & (i - 1))}.")]
    for j in range(r):
        places = [i for i in range(1, len(word) + 1) if i >> j & 1]
        word[2 ** j - 1] = sum(word[i - 1] for i in places) % 2
        steps.append(_say(f"Check {2 ** j}: the places {', '.join(map(str, places))} need an even number of ones, so place {2 ** j} is {word[2 ** j - 1]}."))
    return [str(v) for v in word], steps, "One flipped bit can be found and repaired."


def repair_bits(word: list) -> tuple:
    _bits(word)
    if not 3 <= len(word) <= MAX_LENGTH - 1:
        raise MathLimitError(f"From 3 to {MAX_LENGTH - 1} bits.")
    steps, wrong = [], []
    j = 0
    while 2 ** j <= len(word):
        places = [i for i in range(1, len(word) + 1) if i >> j & 1]
        odd = sum(word[i - 1] for i in places) % 2
        if odd:
            wrong.append(2 ** j)
        steps.append(_say(f"Check {2 ** j}: the places {', '.join(map(str, places))} have an {'odd' if odd else 'even'} number of ones{', so something is wrong' if odd else ''}."))
        j += 1
    at = sum(wrong)
    if not at:
        return [str(v) for v in word], [*steps, _say("All checks are fine.")], "Nothing to repair."
    if at > len(word):
        return ("word", "more than one mistake"), [*steps, _say(f"{' + '.join(map(str, wrong))} = {at}, and there's no such place.")], ""
    fixed = [1 - v if i == at else v for i, v in enumerate(word, 1)]
    return [str(v) for v in fixed], [*steps, _say(f"Add the failed checks: {' + '.join(map(str, wrong))}{f' = {at}' if len(wrong) > 1 else ''}. So place {at} is wrong. Flip it.")], "That's right if only one bit was flipped."


def reed_solomon(message: list, length: int, n: int) -> tuple:
    _prime_clock(n, TO_DIVIDE)
    message = _word(message, n)
    if not len(message) <= length <= min(n, MAX_LENGTH):
        raise MathDomainError(f"The length has to be from {len(message)} to {min(n, MAX_LENGTH)} here.", hint="You need at least as many numbers as in the message, and the clock has to have enough places.")
    p = _trim(message)
    sent = [sum(c * i ** k for k, c in enumerate(p)) % n for i in range(length)]
    extra = length - len(message)
    steps = [_say(f"The message is a polynomial, the constant first: {_text(p, 'x')}."), _say(f"Send its values at 0 to {length - 1}: {_row(sent)}.")]
    return [str(v) for v in sent], steps, f"Any {len(message)} of the {length} numbers are enough. So {extra} may get lost, or {extra // 2} may be wrong."


def _through(points: list, n: int) -> list:
    """The polynomial of the smallest degree through points with different places."""
    out = [0]
    for i, (a, v) in enumerate(points):
        piece, below = [v], 1
        for j, (b, _) in enumerate(points):
            if j != i:
                piece, below = _mul(piece, [-b % n, 1], n), below * (a - b) % n
        out = _add(out, _mul(piece, [pow(below, -1, n)], n), n)
    return out


def rs_repair(got: list, k: int, n: int) -> tuple:
    _prime_clock(n, TO_DIVIDE)
    got = _word(got, n)
    size = len(got)
    if size > min(n, MAX_SENT):
        raise MathLimitError(f"Up to {min(n, MAX_SENT)} numbers here.")
    if not 1 <= k <= size:
        raise MathDomainError(f"The message has from 1 to {size} numbers here.")
    may = (size - k) // 2
    points = list(enumerate(got))
    for some in itertools.combinations(points, k):
        p = _through(list(some), n)
        right = [sum(c * i ** e for e, c in enumerate(p)) % n for i in range(size)]
        wrong = [i for i in range(size) if right[i] != got[i]]
        if len(wrong) <= may:
            steps = [_say(f"Look for a polynomial of degree {k - 1} or less that has all these values, except for {may} at most."),
                     _say(f"{_text(p, 'x')} has {'all of them' if not wrong else f'{size - len(wrong)} of the {size}'}.")]
            if wrong:
                steps.append(_say(f"Wrong {'was the value' if len(wrong) == 1 else 'were the values'} at {', '.join(map(str, wrong))}. Right is {_row(right)}."))
            return [str(c) for c in [*p, *[0] * (k - len(p))]], steps, "This is the message, the constant first. There can't be a second one that fits so well."
    return ("word", "too many mistakes"), [_say(f"No polynomial of degree {k - 1} or less has {size - may} of these {size} values.")], ""
